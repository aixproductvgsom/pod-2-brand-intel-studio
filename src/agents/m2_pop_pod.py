import json
import os
import urllib.request
from pydantic import BaseModel, Field

from src.utils.llm_router import get_api_keys, invoke_structured_llm


class ComparisonRow(BaseModel):
    dimension: str = Field(description="Attribute compared (e.g., Price & Pack Size, Sugar & Ingredients, Occasion, Distribution)")
    market_standard: str = Field(description="How the market leader (e.g., Coke/Pepsi) performs on this dimension")
    your_sku: str = Field(description="How our SKU performs on this dimension")
    classification: str = Field(description="Either 'Point of Parity (POP)' or 'Point of Difference (POD)'")


class PopPodAnalysis(BaseModel):
    benchmark_brand: str = Field(description="Name of the market standard benchmark brand")
    category_entry_point: str = Field(description="Primary consumer occasion or trigger where both brands compete")
    points_of_parity: list[str] = Field(description="3 mandatory category table-stakes our SKU matches so consumers trust it")
    points_of_difference: list[str] = Field(description="3 clear, defensible advantages over the market standard")
    comparison_matrix: list[ComparisonRow] = Field(description="4-5 row head-to-head comparison matrix")
    asci_safe_watchout: str = Field(
        description="1-sentence reminder on avoiding direct disparagement of the rival under ASCI comparative ad rules"
    )
    pod_brief_snippet: str = Field(
        description="1-2 sentence ASCI-compliant positioning hook ready to inject into our SKU campaign brief"
    )


DEMO_POP_POD = {
    "benchmark_brand": "Coca-Cola & Pepsi (250ml/300ml Cans)",
    "category_entry_point": "Afternoon desk slump & quick-commerce chilled refreshment impulse (3 PM – 6 PM)",
    "points_of_parity": [
        "Impulse-friendly ₹40 single-serve 250ml chilled can format",
        "Instant cold-drink refreshment cue suited for 10-minute quick-commerce delivery",
        "Full FSSAI licensing, shelf-stable packaging, and clear nutritional labeling",
    ],
    "points_of_difference": [
        "Real brewed Tulsi & Ginger botanicals instead of synthetic cola flavoring and caramel color",
        "Low-sugar formulation positioned for daily afternoon guilt-free consumption vs. ~26g sugar in standard colas",
        "Functional 'clean reset' positioning rather than heavy meal-combo or party-mixer positioning",
    ],
    "comparison_matrix": [
        {
            "dimension": "Price & Pack Format",
            "market_standard": "₹40 for 250ml/300ml sleek aluminum can",
            "your_sku": "₹40 for 250ml chilled slim can",
            "classification": "Point of Parity (POP)",
        },
        {
            "dimension": "Core Refreshment Cue",
            "market_standard": "High-carbonation sweet cola rush",
            "your_sku": "Crisp brewed Tulsi-Ginger botanical lift",
            "classification": "Point of Difference (POD)",
        },
        {
            "dimension": "Sugar & Clean Label",
            "market_standard": "High added sugar (~10.6g/100ml) + artificial colors",
            "your_sku": "Low-sugar recipe with transparent nutritional footnote",
            "classification": "Point of Difference (POD)",
        },
        {
            "dimension": "Primary Occasion",
            "market_standard": "Social gatherings, fast-food meals, mass impulse",
            "your_sku": "Solo workday afternoon reset via Blinkit/Zepto",
            "classification": "Point of Difference (POD)",
        },
    ],
    "asci_safe_watchout": (
        "Highlight our own low-sugar botanical recipe positively without naming or disparaging "
        "Coca-Cola or Pepsi directly in ad headlines, keeping claims 100% ASCI-compliant."
    ),
    "pod_brief_snippet": (
        "Differentiate from sugary mainstream colas by owning the ₹40 daily afternoon desk-reset occasion "
        "with crisp brewed Tulsi-Ginger botanicals and transparent low-sugar refreshment."
    ),
}



def _fetch_benchmark_context(query: str) -> str:
    tavily_key = os.getenv("TAVILY_API_KEY", "").strip()
    if not tavily_key:
        return ""
    try:
        payload = json.dumps(
            {
                "api_key": tavily_key,
                "query": query,
                "search_depth": "basic",
                "max_results": 4,
            }
        ).encode("utf-8")
        req = urllib.request.Request(
            "https://api.tavily.com/search",
            data=payload,
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=12) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        return "\n".join(
            f"- {r.get('title', '')}: {r.get('content', '')}" for r in data.get("results", [])
        )
    except Exception:
        return ""


def _build_dynamic_fallback(your_sku: str, market_leader: str) -> dict:
    """Synthesize an SKU-matched POP/POD matrix if free-tier quota is exhausted."""
    quoted = re.search(r"['\"]([^'\"]+)['\"]", your_sku)
    sku_title = quoted.group(1) if quoted else "New Launch SKU"
    price_match = re.search(r"(?:Rs\.?|₹)\s*(\d+(?:/\w+)?)", your_sku, re.IGNORECASE)
    price_str = f"₹{price_match.group(1)}" if price_match else "Competitive MRP"
    leader = market_leader.strip() or "Category Market Leader"

    return {
        "benchmark_brand": leader,
        "category_entry_point": f"Everyday urban quick-commerce and modern-trade impulse occasion for {sku_title}",
        "points_of_parity": [
            f"Accessible {price_str} pack architecture aligned with mainstream shopper price-pack expectations",
            "10-minute quick-commerce and modern retail shelf readiness",
            "Mandatory FSSAI licensing, net-weight disclosure, and compliant nutritional labeling",
        ],
        "points_of_difference": [
            f"Differentiated formulation in {sku_title} tailored to ingredient-conscious urban consumers",
            "Transparent claim disclosures and brand-locked visual hierarchy vs. cluttered mass-market packs",
            "Targeted solo workday and mindful consumption occasion rather than generic mass commodity positioning",
        ],
        "comparison_matrix": [
            {"dimension": "Price & Pack Architecture", "market_standard": f"Standard mass-market pack benchmarked by {leader}", "your_sku": f"{sku_title} at {price_str}", "classification": "Point of Parity (POP)"},
            {"dimension": "Formulation & Ingredient Edge", "market_standard": "Conventional mass-market formulation prioritized for scale", "your_sku": "Differentiated hero ingredients with transparent label disclosures", "classification": "Point of Difference (POD)"},
            {"dimension": "Target Consumption Moment", "market_standard": "Broad household and general impulse occasions", "your_sku": "High-frequency urban desk, commute, and mindful lifestyle moments", "classification": "Point of Difference (POD)"},
            {"dimension": "Regulatory & Packaging Trust", "market_standard": "Standard FSSAI and statutory pack declarations", "your_sku": "Dedicated bottom-right FSSAI + net-weight zone and verified claim footnotes", "classification": "Point of Parity (POP)"},
        ],
        "asci_safe_watchout": f"Lead positively with {sku_title}'s own ingredient and occasion strengths without naming or disparaging {leader} in consumer-facing creatives.",
        "pod_brief_snippet": f"Position {sku_title} ({price_str}) as the transparent, modern upgrade for everyday quick-commerce occasions using verified ingredient cues and zero unverified superlatives.",
    }


def generate_pop_pod_analysis(your_sku: str, market_leader: str, demo_mode: bool = False) -> dict:
    """Compares the user's SKU against a category market standard for POP & POD."""
    if demo_mode or not get_api_keys():
        return DEMO_POP_POD if "tulsi" in your_sku.lower() else _build_dynamic_fallback(your_sku, market_leader)

    web_context = _fetch_benchmark_context(
        f"{market_leader} India product pricing ingredients positioning marketing"
    )

    prompt = f"""
You are a Senior Brand Strategist applying Kevin Lane Keller's Points of Parity (POP) and
Points of Difference (POD) framework for an Indian FMCG launch.

Our Product Brief: {your_sku}
Market Standard Benchmark: {market_leader}

Live Market Context:
{web_context or 'Use established Indian FMCG market benchmarks for this category.'}

Compare our product directly against the market standard on Points of Parity (category table stakes we match)
and Points of Difference (where we beat the incumbent). Ensure the brief snippet obeys Indian ASCI & FSSAI rules
(no unverified medical cures or '100% natural' superlatives, and no direct brand disparagement).
"""

    try:
        analysis: PopPodAnalysis = invoke_structured_llm(PopPodAnalysis, prompt)
        return analysis.model_dump()
    except Exception as exc:
        print(f"[POP/POD Fallback] Live router saturated ({exc}); returning dynamic SKU matrix.", flush=True)
        return _build_dynamic_fallback(your_sku, market_leader)
