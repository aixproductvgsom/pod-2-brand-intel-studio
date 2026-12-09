import json
import os
import urllib.request
from pydantic import BaseModel, Field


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

MODEL_CANDIDATES = [
    "gemini-3.5-flash-lite",
    "gemini-2.5-flash-lite",
    "gemini-2.0-flash",
]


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


def generate_pop_pod_analysis(your_sku: str, market_leader: str, demo_mode: bool = False) -> dict:
    """Compares the user's SKU against a category market standard for POP & POD."""
    if demo_mode:
        return DEMO_POP_POD

    api_key = os.getenv("GOOGLE_API_KEY") or os.getenv("GEMINI_API_KEY")
    if not api_key:
        return DEMO_POP_POD

    web_context = _fetch_benchmark_context(
        f"{market_leader} India product pricing ingredients positioning marketing"
    )

    from google import genai

    client = genai.Client(api_key=api_key)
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

    last_err = None
    for model_name in MODEL_CANDIDATES:
        try:
            response = client.models.generate_content(
                model=model_name,
                contents=prompt,
                config={
                    "response_mime_type": "application/json",
                    "response_schema": PopPodAnalysis,
                },
            )
            return json.loads(response.text)
        except Exception as exc:
            last_err = exc
            continue

    raise RuntimeError(f"POP/POD benchmark failed across models {MODEL_CANDIDATES}: {last_err}")