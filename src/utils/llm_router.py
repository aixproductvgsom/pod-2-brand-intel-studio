import os
import random
import re
import time
from typing import Type

from dotenv import load_dotenv
from langchain_google_genai import ChatGoogleGenerativeAI
from pydantic import BaseModel

load_dotenv(override=True)

SKIP_TEXT_KEYWORDS = (
    "embedding",
    "imagen",
    "veo",
    "tts",
    "image",
    "aqa",
    "robotics",
    "computer-use",
    "deep-research",
    "banana",
    "audio",
    "video",
    "live",
    "gemini-2.0",
    "gemini-1.5",
)

FALLBACK_FREE_MODELS = [
    "gemini-3.8-flash",
    "gemini-3.7-flash",
    "gemini-3.6-flash",
    "gemini-3.5-flash-lite",
    "gemini-3.5-flash",
    "gemini-3.1-flash-lite",
    "gemini-2.5-flash",
]

_DISCOVERED_MODELS: list[str] | None = None
_PERMANENT_BANNED: set[tuple[int, str]] = set()
_COOLDOWN_UNTIL: dict[tuple[int, str], float] = {}
_STICKY_WINNER: tuple[int, str] | None = None
_CHAIN_CACHE: dict[tuple[int, str, str], object] = {}


def get_api_keys() -> list[str]:
    """Collect one or more Gemini API keys from environment or Streamlit secrets."""
    raw_entries = []
    for var in (
        "GOOGLE_API_KEY",
        "GEMINI_API_KEY",
        "GOOGLE_API_KEY_2",
        "GEMINI_API_KEY_2",
        "GOOGLE_API_KEY_3",
        "GEMINI_API_KEY_3",
    ):
        val = os.getenv(var, "").strip()
        if val:
            raw_entries.extend(k.strip().strip('"').strip("'") for k in val.split(",") if k.strip())

    unique_keys = []
    for key in raw_entries:
        if key not in unique_keys:
            unique_keys.append(key)
    return unique_keys


def _model_priority(model_name: str) -> tuple:
    """Ranks newest free-tier friendly 3.x Flash / Flash-Lite models highest."""
    low = model_name.lower()
    ver_match = re.search(r"gemini-(\d+)(?:\.(\d+))?", low)
    major = int(ver_match.group(1)) if ver_match else 0
    minor = int(ver_match.group(2)) if ver_match and ver_match.group(2) else 0

    is_preview = "preview" in low or "exp" in low or "thinking" in low
    is_lite = "flash-lite" in low
    is_flash = "flash" in low and not is_lite

    if major == 3 and (is_flash or is_lite) and not is_preview:
        return (0, -major, -minor, 0 if is_flash else 1, low)
    if low == "gemini-2.5-flash":
        return (1, -major, -minor, 0, low)
    if "flash" in low and is_preview:
        return (2, -major, -minor, 0, low)
    if is_lite:
        return (3, -major, -minor, 0, low)
    if "hydrogen" in low or "neon" in low:
        return (4, -major, -minor, 0, low)
    return (5, -major, -minor, 0, low)


def get_active_text_models() -> list[str]:
    """Discover and sort text-capable Gemini models once per session."""
    global _DISCOVERED_MODELS
    if _DISCOVERED_MODELS is not None:
        return _DISCOVERED_MODELS

    keys = get_api_keys()
    if not keys:
        _DISCOVERED_MODELS = list(FALLBACK_FREE_MODELS)
        return _DISCOVERED_MODELS

    try:
        from google import genai

        client = genai.Client(api_key=keys[0])
        found = []
        for model in client.models.list():
            name = (getattr(model, "name", "") or "").replace("models/", "")
            low = name.lower()
            if not low.startswith("gemini-"):
                continue
            if any(skip in low for skip in SKIP_TEXT_KEYWORDS):
                continue
            actions = getattr(model, "supported_actions", None) or []
            if actions and "generateContent" not in actions:
                continue
            found.append(name)

        ordered = sorted(set(found), key=_model_priority)
        if ordered:
            _DISCOVERED_MODELS = ordered
            print(f"[LLM Router] Healthy text pool prioritized: {ordered}", flush=True)
            return _DISCOVERED_MODELS
    except Exception:
        pass

    _DISCOVERED_MODELS = list(FALLBACK_FREE_MODELS)
    return _DISCOVERED_MODELS


def _get_chain(key_idx: int, api_key: str, model_name: str, schema: Type[BaseModel]):
    cache_key = (key_idx, model_name, schema.__name__)
    if cache_key not in _CHAIN_CACHE:
        _CHAIN_CACHE[cache_key] = ChatGoogleGenerativeAI(
            model=model_name,
            google_api_key=api_key,
            temperature=0.2,
            timeout=42,
            max_retries=0,
        ).with_structured_output(schema)
    return _CHAIN_CACHE[cache_key]


def _classify_error(err_text: str) -> str:
    """Distinguish invalid keys, dead/zero-quota models, and temporary spikes."""
    up = err_text.upper()
    if "API_KEY_INVALID" in up or "API KEY NOT VALID" in up:
        return "FATAL_KEY"
    if any(tok in up for tok in (
        "404", "NOT_FOUND", "NO LONGER AVAILABLE", "LIMIT: 0",
        "QUOTA_LIMIT_VALUE: 0", "INVALID_ARGUMENT", "NOT SUPPORTED",
        "PERMISSION_DENIED", "403",
    )):
        return "BAN_MODEL"
    if "429" in up or "RESOURCE_EXHAUSTED" in up or "QUOTA" in up:
        return "COOLDOWN_429"
    return "COOLDOWN_503"


def invoke_structured_llm(schema: Type[BaseModel], prompt: str, config=None, max_rounds: int = 3):
    """Execute structured generation with sticky routing and circuit-breaker quarantine."""
    global _STICKY_WINNER

    keys = get_api_keys()
    if not keys:
        raise RuntimeError("Missing GOOGLE_API_KEY / GEMINI_API_KEY in environment or Streamlit Secrets.")

    models = get_active_text_models()
    last_err = None

    for round_idx in range(max_rounds):
        now = time.monotonic()
        ready_pairs: list[tuple[int, str]] = []
        cooling_pairs: list[tuple[float, int, str]] = []

        for model_name in models:
            for key_idx in range(len(keys)):
                pair = (key_idx, model_name)
                if pair in _PERMANENT_BANNED:
                    continue
                until = _COOLDOWN_UNTIL.get(pair, 0.0)
                if until <= now:
                    ready_pairs.append(pair)
                else:
                    cooling_pairs.append((until, key_idx, model_name))

        if _STICKY_WINNER and _STICKY_WINNER in ready_pairs:
            ready_pairs.remove(_STICKY_WINNER)
            ready_pairs.insert(0, _STICKY_WINNER)

        if not ready_pairs and cooling_pairs:
            cooling_pairs.sort(key=lambda item: item[0])
            wait_s = min(4.0, max(0.5, cooling_pairs[0][0] - now))
            time.sleep(wait_s)
            ready_pairs = [(key_idx, model_name) for _, key_idx, model_name in cooling_pairs[:4]]

        for key_idx, model_name in ready_pairs:
            pair = (key_idx, model_name)
            chain = _get_chain(key_idx, keys[key_idx], model_name, schema)
            try:
                result = chain.invoke(prompt, config=config)
                _STICKY_WINNER = pair
                _COOLDOWN_UNTIL.pop(pair, None)
                return result
            except Exception as exc:
                last_err = exc
                verdict = _classify_error(str(exc))

                if verdict == "FATAL_KEY" and len(keys) == 1:
                    raise

                if verdict in {"BAN_MODEL", "FATAL_KEY"}:
                    _PERMANENT_BANNED.add(pair)
                    if _STICKY_WINNER == pair:
                        _STICKY_WINNER = None
                    print(f"[LLM Router] Permanently skipping {model_name} (unsupported/0-quota on key).", flush=True)
                elif verdict == "COOLDOWN_429":
                    _COOLDOWN_UNTIL[pair] = time.monotonic() + 45.0
                    if _STICKY_WINNER == pair:
                        _STICKY_WINNER = None
                    print(f"[LLM Router] {model_name} hit RPM cap -> cooling 45s, hopping to next model...", flush=True)
                else:
                    _COOLDOWN_UNTIL[pair] = time.monotonic() + 15.0
                    if _STICKY_WINNER == pair:
                        _STICKY_WINNER = None
                    print(f"[LLM Router] {model_name} busy -> cooling 15s, hopping to next model...", flush=True)

                time.sleep(0.15 + random.uniform(0.05, 0.15))

        if round_idx < max_rounds - 1:
            pause = 1.5 * (round_idx + 1)
            print(f"[LLM Router] All ready pools busy; waiting {pause:.1f}s before pass {round_idx + 2}...", flush=True)
            time.sleep(pause)

    raise RuntimeError(f"All free-tier Gemini pools temporarily saturated: {last_err}")
