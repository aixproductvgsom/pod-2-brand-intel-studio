import json
from datetime import datetime
from pathlib import Path

MEMORY_FILE = Path("data/campaign_memory.json")


def load_memories() -> list[dict]:
    if not MEMORY_FILE.exists():
        return []
    try:
        data = json.loads(MEMORY_FILE.read_text(encoding="utf-8"))
        return data if isinstance(data, list) else []
    except Exception:
        return []


def save_outcome_memory(category: str, sku_brief: str, winning_hook: str,
                        observed_ctr_pct: float, territory: str, units_ordered: int,
                        sell_through_pct: int, lesson_note: str) -> dict:
    memories = load_memories()
    entry = {
        "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M"),
        "category": category,
        "sku_snippet": sku_brief[:90],
        "winning_hook": winning_hook,
        "observed_ctr_pct": round(observed_ctr_pct, 2),
        "territory": territory,
        "units_ordered": int(units_ordered),
        "sell_through_pct": int(sell_through_pct),
        "lesson_note": lesson_note.strip(),
    }
    memories.insert(0, entry)
    MEMORY_FILE.parent.mkdir(parents=True, exist_ok=True)
    MEMORY_FILE.write_text(json.dumps(memories[:20], indent=2), encoding="utf-8")
    return entry


def get_learned_prompt_context(category: str = "") -> str:
    """Return concise prior-campaign lessons for the Creative Drafter."""
    memories = load_memories()
    if not memories:
        return ""

    cat_low = category.lower().split("(")[0].strip()
    matched = [m for m in memories if not cat_low or cat_low in m.get("category", "").lower()][:2]
    if not matched:
        matched = memories[:2]

    lines = ["LEARNED FIELD INSIGHTS FROM PRIOR CAMPAIGNS (Apply where relevant while obeying all compliance rules):"]
    for memory in matched:
        lines.append(
            f"- [{memory.get('category', 'FMCG')} | CTR {memory.get('observed_ctr_pct')}% | "
            f"Sell-through {memory.get('sell_through_pct')}%]: Winning hook pattern was "
            f"\"{memory.get('winning_hook', '')}\". Lesson: {memory.get('lesson_note', '')}"
        )
    return "\n".join(lines)
