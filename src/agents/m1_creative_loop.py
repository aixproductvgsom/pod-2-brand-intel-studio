import time
from pathlib import Path
from typing import List, Literal, Optional, TypedDict

from dotenv import load_dotenv
from langchain_community.vectorstores import FAISS
from langchain_core.documents import Document
from langchain_google_genai import GoogleGenerativeAIEmbeddings
from langgraph.graph import END, START, StateGraph
from pydantic import BaseModel, Field

from src.utils.llm_router import get_api_keys, invoke_structured_llm
from src.utils.campaign_memory import get_learned_prompt_context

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

_FAISS_CACHE: dict[str, tuple[int, object, list[str]]] = {}


def _read_rule_chunks(rules_path: str = "data/brand_guidelines/fmcg_claims_rules.md") -> tuple[Path, int, list[str]]:
    path = Path(rules_path).resolve()
    text = path.read_text(encoding="utf-8")
    chunks = [line.strip() for line in text.splitlines() if line.strip().startswith("- **RULE-")]
    if not chunks:
        raise ValueError(f"No rules found in {rules_path}. Ensure lines start with '- **RULE-01...'.")
    return path, path.stat().st_mtime_ns, chunks


def retrieve_compliance_rules_text(query: str, rules_path: str = "data/brand_guidelines/fmcg_claims_rules.md") -> str:
    """Reuse cached FAISS index and fall back to all rule text if embeddings are busy."""
    path, mtime_ns, chunks = _read_rule_chunks(rules_path)
    cache_key = str(path)

    try:
        cached = _FAISS_CACHE.get(cache_key)
        if cached and cached[0] == mtime_ns:
            retriever = cached[1]
        else:
            keys = get_api_keys()
            api_key = keys[0] if keys else None
            docs = [Document(page_content=chunk, metadata={"source": rules_path}) for chunk in chunks]
            embeddings = GoogleGenerativeAIEmbeddings(
                model="models/gemini-embedding-001",
                google_api_key=api_key,
            )
            vectorstore = FAISS.from_documents(docs, embeddings)
            retriever = vectorstore.as_retriever(search_kwargs={"k": min(8, len(chunks))})
            _FAISS_CACHE[cache_key] = (mtime_ns, retriever, chunks)

        matched_docs = retriever.invoke(query)
        return "\n".join(doc.page_content for doc in matched_docs)
    except Exception as exc:
        print(f"[FAISS Fallback] Embedding API busy ({exc}); loading all {len(chunks)} rules directly.", flush=True)
        return "\n".join(chunks)

#======================================================
# BLOCK 4: THE THREE WORKER NODES
#======================================================


def retrieve_rules_node(state: BrandStudioState) -> dict:
    """Worker 1: Pull the matching compliance rules onto the clipboard."""
    print("[1/3] Loading compliance rules...", flush=True)
    rules_text = retrieve_compliance_rules_text(f"{state['sku_brief']} {state['brand_palette']}")
    return {"retrieved_rules": rules_text, "audit_log": [], "revision_count": 0}

def drafter_node(state: BrandStudioState) -> dict:
    """Worker 2 (The Writer): Drafts on Attempt 1, then patches compliance fixes on retries."""
    attempt = state["revision_count"] + 1
    print(f"[2/3] Drafter writing Attempt #{attempt}...", flush=True)
    correction_notes = ""
    learned_context = get_learned_prompt_context(state["sku_brief"])
    learned_block = f"\n\n{learned_context}" if learned_context else ""

    if not state["audit_log"]:
        prompt = (
            f"You are a Senior FMCG Brand Copywriter & Art Director.\n"
            f"Create an A/B shopper creative pack across 1:1, 9:16, and 16:9 formats.\n"
            f"Follow every creative request in the SKU BRIEF closely.\n\n"
            f"SKU BRIEF:\n{state['sku_brief']}\n\n"
            f"APPROVED BRAND PALETTE:\n{state['brand_palette']}"
            f"{correction_notes}"
            f"{learned_block}"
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
    draft: CreativePack = invoke_structured_llm(CreativePack, prompt)
    print(f"     -> Draft #{attempt} ready in {time.perf_counter() - t0:.1f}s.", flush=True)
    return {"current_draft": draft.model_dump(), "revision_count": attempt}

def critic_node(state: BrandStudioState) -> dict:
    """Worker 3 (The Strict Boss): Audits the draft against every rule."""
    print(f"[3/3] Critic auditing Attempt #{state['revision_count']}...", flush=True)
    prompt = (
        f"You are a strict FMCG Brand & Regulatory Compliance Auditor.\n"
        f"Check the Creative Pack below against EVERY rule in the COMPLIANCE RULESET and the APPROVED BRAND PALETTE.\n"
        f"NOTE ON COLORS (RULE-04): The APPROVED BRAND PALETTE below is the single source of truth for allowed hex codes. "
        f"Ignore any conflicting example hex codes inside the ruleset text, and fail RULE-04 ONLY if the draft uses a hex code outside APPROVED BRAND PALETTE.\n"
        f"NOTE ON FOOTNOTES (RULE-03): Accept minor spelling variations ('occurring' vs 'occuring') as compliant.\n"
        f"If any unauthorized hex code, medical claim, superlative, missing footnote, or missing bottom-right FSSAI/net-weight zone remains, return FAIL.\n\n"
        f"COMPLIANCE RULESET:\n{state['retrieved_rules']}\n\n"
        f"APPROVED BRAND PALETTE (SINGLE SOURCE OF TRUTH FOR HEX CODES):\n{state['brand_palette']}\n\n"
        f"CREATIVE PACK TO AUDIT (Attempt #{state['revision_count']}):\n{state['current_draft']}"
    )
    t0 = time.perf_counter()
    verdict: CriticVerdict = invoke_structured_llm(CriticVerdict, prompt)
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

def should_loop_back(state: BrandStudioState) -> str:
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
