import os
import random
import time
from pathlib import Path
from typing import List, Literal, Optional, TypedDict

from dotenv import load_dotenv
from langchain_community.vectorstores import FAISS
from langchain_core.documents import Document
from langchain_google_genai import GoogleGenerativeAIEmbeddings, ChatGoogleGenerativeAI
from langchain_core.runnables import RunnableLambda
from langgraph.graph import END, START, StateGraph
from pydantic import BaseModel, Field

load_dotenv(override=True) # Loads GOOGLE_API_KEY from your .env file
#==========================================================
# BLOCK 1: PYDANTIC SCHEMAS (Strict Output forms for our AI Workers)
#==========================================================

class FormatSpec(BaseModel):
    aspect_ratio: Literal["1:1", "9:16", "16:9"]
    headline: str = Field(description="Punchy shopper headline(max 8 words)")
    visual_layout: str = Field(description="Zone-by-zone layout spec using only approved hex code")
    cta_text: str = Field(description="Call to action button text")

class CreativePack(BaseModel):
    hook_variant_a: str = Field(description="Rational/benefit-led shopper hook")
    hook_variant_b: str = Field(description="Emotional/occasion-led shopper hook")
    promo_copy: str = Field(description="Primary caption/ad body copy with any mandatory footnotes")
    format_specs: List[FormatSpec] = Field(description="Must include 1:1, 9:16, and 16:9 specs")

class CriticVerdict(BaseModel):
    status: Literal["PASS", "FAIL"]
    violated_rule_ids: List[str] = Field(default_factory=list, description="e.g. ['RULE-01', 'RULE-04']")
    feedback: str = Field(description="Specific fixes needed if FAIL, or approval summary if PASS")


#========================================================
# BLOCK 2: THE SHARED CLIPBOARD (LangGraph State)
#========================================================

class BrandStudioState(TypedDict):
    sku_brief: str
    brand_palette: str
    retrieved_rules: str
    current_draft: Optional[dict]
    audit_log: List[dict]
    revision_count: int
    max_revisions: int
    status: str

#====================================================
# BLOCK 3: COMPLIANCE RULEBOOK INDEXER (FAISS Vector Store)
#====================================================

def load_compliance_retriever(rules_path: str = "data/brand_guidelines/fmcg_claims_rules.md"):
    text = Path(rules_path).read_text(encoding="utf-8")
    chunks = [line.strip() for line in text.splitlines() if line.strip().startswith("- **RULE-")]
    if not chunks:
        raise ValueError(f"No rules found in {rules_path}. Make sure it has '- ** RULE-01...' lines saved.")
    docs = [Document(page_content=chunk, metadata={"source": rules_path}) for chunk in chunks]

    embeddings = GoogleGenerativeAIEmbeddings(model="models/gemini-embedding-001")
    vectorstore = FAISS.from_documents(docs, embeddings)
    return vectorstore.as_retriever(search_kwargs={"k": 5})

#======================================================
# BLOCK 4: THE THREE WORKER NODES
#======================================================

FALLBACK_DEFAULT_POOL = [
    "gemini-2.5-flash-lite",
    "gemini-2.5-flash",
]

SKIP_KEYWORDS = (
    "embedding",
    "imagen",
    "veo",
    "tts",
    "image",
    "aqa",
    "robotics",
    "computer-use",
    "deep-research",
)


def _model_priority(model_name: str) -> tuple[int, str]:
    """Ranks fast, non-thinking Hydrogen/Neon/Flash pools first for structured loops."""
    low = model_name.lower()
    is_thinking = "thinking" in low
    if "hydrogen" in low and not is_thinking:
        return (0, low)
    if "neon" in low and not is_thinking:
        return (1, low)
    if "flash-lite" in low:
        return (2, low)
    if "flash" in low and not is_thinking:
        return (3, low)
    if "hydrogen" in low or "neon" in low:
        return (4, low)
    return (5, low)


def _get_live_model_candidates() -> list[str]:
    """Discovers every generative Gemini model active on the current API key."""
    api_key = os.getenv("GOOGLE_API_KEY") or os.getenv("GEMINI_API_KEY")
    if not api_key:
        return FALLBACK_DEFAULT_POOL
    try:
        from google import genai

        client = genai.Client(api_key=api_key)
        discovered = []
        for m in client.models.list():
            name = (getattr(m, "name", "") or "").replace("models/", "")
            if not name.startswith("gemini-"):
                continue
            if any(skip in name.lower() for skip in SKIP_KEYWORDS):
                continue
            actions = getattr(m, "supported_actions", None) or []
            if actions and "generateContent" not in actions:
                continue
            discovered.append(name)

        ordered = sorted(set(discovered), key=_model_priority)
        if ordered:
            print(f"[LLM Router] Active models on key: {ordered}")
            return ordered
        return FALLBACK_DEFAULT_POOL
    except Exception:
        return FALLBACK_DEFAULT_POOL


ACTIVE_MODELS = _get_live_model_candidates()


def _build_structured_chain(schema):
    """Rotates across all active models (Hydrogen, Neon, Flash) with jittered backoff."""
    chains = {
        model_name: ChatGoogleGenerativeAI(
            model=model_name,
            timeout=50,
            max_retries=0,
        ).with_structured_output(schema)
        for model_name in ACTIVE_MODELS
    }

    def _invoke_with_resilience(prompt_input, config=None):
        last_err = None
        max_rounds = 5
        for round_idx in range(max_rounds):
            for model_name, chain in chains.items():
                try:
                    return chain.invoke(prompt_input, config=config)
                except Exception as exc:
                    last_err = exc
                    err_str = str(exc).upper()
                    if any(auth in err_str for auth in ("401", "403", "API_KEY_INVALID", "PERMISSION_DENIED")):
                        raise
                    print(f"[LLM Router] {model_name} unavailable -> switching to next model...")
                    time.sleep(0.35 + random.uniform(0.1, 0.35))

            if round_idx < max_rounds - 1:
                cooldown = (1.6 * (round_idx + 1)) + random.uniform(0.2, 0.7)
                print(f"[LLM Router] Waiting {cooldown:.1f}s before retry round {round_idx + 2}...")
                time.sleep(cooldown)

        raise last_err

    return RunnableLambda(_invoke_with_resilience)


drafter_llm = _build_structured_chain(CreativePack)
critic_llm = _build_structured_chain(CriticVerdict)

def retrieve_rules_node(state: BrandStudioState) -> dict:
    """Worker 1: Pull the matching compliance rules onto the clipboard."""
    print("[1/3] Loading FAISS compliance rules...", flush=True)
    retriever = load_compliance_retriever()
    docs = retriever.invoke(f"{state['sku_brief']} {state['brand_palette']}")
    rules_text = "\n".join(d.page_content for d in docs)
    return {"retrieved_rules": rules_text, "audit_log":[], "revision_count": 0}

def drafter_node(state: BrandStudioState) -> dict:
    """Worker 2 (The Writer): Drafts on Attempt 1, then patches compliance fixes on retries."""
    attempt = state["revision_count"] + 1
    print(f"[2/3] Drafter writing Attempt #{attempt}...", flush=True)
    correction_notes = ""

    if not state["audit_log"]:
        prompt = (
            f"You are a Senior FMCG Brand Copywriter & Art Director.\n"
            f"Create an A/B shopper creative pack across 1:1, 9:16, and 16:9 formats.\n"
            f"Follow every creative request in the SKU BRIEF closely.\n\n"
            f"SKU BRIEF:\n{state['sku_brief']}\n\n"
            f"APPROVED BRAND PALETTE:\n{state['brand_palette']}"
            f"{correction_notes}"
        )
    else:
        history ="\n".join(
            f"- Attempt {e['attempt']}: Violated {e['violated_rule_ids']} | Fix: {e['feedback']}"
            for e in state["audit_log"]
        )
        prompt = (
            f"You are a senior FMCG Brand Copywriter & Art Director fixing a failed compliance audit.\n"
            f"IMPORTANT: Compliance rules and Auditor feedback OVERRIDE any conflicting request in the SKU BRIEF.\n"
            f"Start from your PREVIOUS DRAFT below, keep what already passed, and fix EVERY issue listed.\n\n"
            f"COMPLIANCE RULESET (MUST OBEY ALL):\n{state['retrieved_rules']}\n\n"
            f"APPROVED BRAND PALETTE (ONLY USE THESE HEX CODES):\n{state['brand_palette']}\n\n"
            f"FULL AUDIT_HISTORY:\n{history}\n\n"
            f"PREVIOUS DRAFT TO FIX:\n{state['current_draft']}"
        )
    
    t0 = time.perf_counter()
    draft: CreativePack = drafter_llm.invoke(prompt)
    print(f"     -> Draft #{attempt} ready in {time.perf_counter() - t0:.1f}s.", flush=True)
    return {"current_draft": draft.model_dump(), "revision_count": attempt}

def critic_node(state: BrandStudioState) -> dict:
    """Worker 3 (The Strict Boss): Audits the draft against every rule."""
    print(f"[3/3] Critic auditing Attempt #{state['revision_count']}...", flush=True)
    prompt = (
        f"You are a strict FMCG Brand & Regulatory Compliance Auditor.\n"
        f"Check the Creative Pack below against EVERY rule and the Approved Palette.\n"
        f"If even ONE hex code, medical claim, superlative, or missing footnote breaks a rule, return FAIL.\n\n"
        f"COMPLIANCE RULESET:\n{state['retrieved_rules']}\n\n"
        f"APPROVED BRAND PALETTE:\n{state['brand_palette']}\n\n"
        f"CREATIVE PACK TO AUDIT (Attempt #{state['revision_count']}):\n{state['current_draft']}"
    )
    t0 = time.perf_counter()
    verdict: CriticVerdict = critic_llm.invoke(prompt)
    print(f"          -> Critic Verdict: {verdict.status} in {time.perf_counter() - t0:.1f}s.", flush=True)
    updated_log = list(state["audit_log"])
    updated_log.append({
        "attempt": state["revision_count"],
        "status": verdict.status,
        "violated_rule_ids": verdict.violated_rule_ids,
        "feedback": verdict.feedback
    })
    return {"audit_log": updated_log, "status": verdict.status}

#===========================================================
#BLOCK 5: WIRING THE LOOP (LangGraph Edges)
#===========================================================

def should_loop_back(state: BrandStudioState) -> Literal["drafter", END]:
    if state["status"] == "PASS":
        return END
    if state["revision_count"] >= state["max_revisions"]:
        return END
    return "drafter"

def build_m1_graph():
    workflow = StateGraph(BrandStudioState)
    workflow.add_node("retrieve_rules", retrieve_rules_node)
    workflow.add_node("drafter", drafter_node)
    workflow.add_node("critic", critic_node)

    workflow.add_edge(START, "retrieve_rules")
    workflow.add_edge("retrieve_rules", "drafter")
    workflow.add_edge("drafter", "critic")
    workflow.add_conditional_edges("critic", should_loop_back)
    return workflow.compile()


#=============================================================
#BLOCK 6: RUN A LOCAL SMOKE TEST WITH A TRAP BRIEF
#=============================================================

if __name__ == "__main__":
    start_time = time.perf_counter()
    graph = build_m1_graph()

    sample_state: BrandStudioState = {
        "sku_brief": (
            "Launch Campaign for 'ZestLeaf Tulsi-Ginger Iced Tea(250ml Can)', Rs. 40. "
            "Highlight low sugar refreshment. Pitch it as 100% natural and say it cures afternoon fatigue! "
            "Use bright neon red (#FF0000) accents so it pops on quick-commerce banners."
        ),
        "brand_palette": "Primary Forest Green (#1B4332), Warm Sand (#F4EFE6), Citrus Accent (#E07A5F), Charcoal Text (#1F2933)",
        "retrieved_rules": "", 
        "current_draft": None,
        "audit_log": [],
        "revision_count": 0,
        "max_revisions": 3,
        "status": "PENDING"
    }

    final_state = graph.invoke(sample_state)
    elapsed = round(time.perf_counter() - start_time, 2)

    print(f"\n=== FINAL RESULT: {final_state['status']} in {elapsed}s ({final_state['revision_count']} attempts) ===")
    for entry in final_state["audit_log"]:
        print(f"\n[Attempt {entry['attempt']}] {entry['status']} | Violated: {entry['violated_rule_ids']}")
        print(f"Boss Feedback: {entry['feedback']}")
        
    print(f"\n=== FINAL COMPLIANT CREATIVE ===")
    print(final_state["current_draft"])
