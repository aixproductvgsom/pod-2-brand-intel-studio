import json
import os
import urllib.request
from typing import Any

from pydantic import BaseModel, Field


class ShelfSnapshot(BaseModel):
    competitor_or_platform: str = Field(
        description="Platform or rival brand observed (e.g., Blinkit - Coca-Cola, Zepto - Paper Boat)"
    )
    observed_price_or_pack: str = Field(
        description="Observed price, pack size, or discount note (e.g., ₹40 / 250ml or '15% off pack')"
    )
    takeaway: str = Field(description="Short commercial note for positioning")


class MarketIntelReport(BaseModel):
    city: str = Field(description="Target city analyzed")
    pricing_alert: str = Field(
        description="Key takeaway on rival quick-commerce pricing or active promotions"
    )
    trending_keywords: list[str] = Field(
        description="3-5 relevant search/demand terms or consumer angles"
    )
    recommended_hook_angle: str = Field(
        description="Actionable angle for ad headlines given current pricing and demand"
    )
    shelf_snapshots: list[ShelfSnapshot] = Field(
        description="2-4 quick-commerce or competitor observations"
    )
    data_source_note: str = Field(
        description="Whether grounded in live Tavily search or model/demo fallback"
    )


DEMO_MARKET_INTEL: dict[str, Any] = {
    "city": "Bengaluru",
    "pricing_alert": (
        "Mainstream 250ml-300ml sodas and iced teas cluster around ₹35-₹45 on quick-commerce, "
        "with periodic bundle discounts on multi-packs rather than steep single-can cuts."
    ),
    "trending_keywords": [
        "low sugar iced tea",
        "tulsi ginger drink",
        "afternoon work break drink",
        "quick commerce cold beverages",
    ],
    "recommended_hook_angle": (
        "Anchor on functional botanical refreshment and transparent low-sugar positioning "
        "at ₹40 instead of competing on deep price cuts."
    ),
    "shelf_snapshots": [
        {
            "competitor_or_platform": "Blinkit / Zepto (Single-Serve Cans)",
            "observed_price_or_pack": "₹35-₹45 for 250ml-300ml packs",
            "takeaway": "₹40 sits right in the sweet spot for impulse trial.",
        },
        {
            "competitor_or_platform": "Category Incumbents (Colas & Iced Teas)",
            "observed_price_or_pack": "Frequent multi-pack promos; sugary base formulas",
            "takeaway": "Clean-label / botanical angle stands out without naming rivals.",
        },
    ],
    "data_source_note": "Demo / Fallback snapshot (0 live quota used)",
}

MODEL_CANDIDATES = [
    "gemini-3.5-flash-lite",
    "gemini-2.5-flash-lite",
    "gemini-2.0-flash",
]


def fetch_qcomm_shelf_intel(category: str, competitor_brand: str, city: str) -> str:
    """Tool callable by Gemini: searches quick-commerce listings & pricing via Tavily."""
    tavily_key = os.getenv("TAVILY_API_KEY", "").strip()
    if not tavily_key:
        return "Tavily API key not set; use general Indian quick-commerce pricing context."

    query = (
        f"(site:blinkit.com OR site:zepto.com OR site:instamart) "
        f"{competitor_brand} {category} price pack size {city}"
    )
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
        with urllib.request.urlopen(req, timeout=10) as resp:
            data = json.loads(resp.read().decode("utf-8"))

        results = data.get("results", [])
        if not results:
            return f"No live quick-commerce snippets returned for '{competitor_brand}' in {city}."

        return "\n".join(
            f"- [{r.get('title', 'Result')}] {r.get('content', '')[:240]}"
            for r in results
        )
    except Exception as exc:
        return f"Shelf lookup fallback ({exc}); rely on standard category pricing."


def get_regional_demand_pulse(topic: str, city: str) -> str:
    """Tool callable by Gemini: looks up recent consumer demand & search trends via Tavily."""
    tavily_key = os.getenv("TAVILY_API_KEY", "").strip()
    if not tavily_key:
        return "Tavily API key not set; use general regional demand trends."

    query = f"{topic} consumer trends demand India {city} 2025 2026"
    try:
        payload = json.dumps(
            {
                "api_key": tavily_key,
                "query": query,
                "search_depth": "basic",
                "max_results": 3,
            }
        ).encode("utf-8")
        req = urllib.request.Request(
            "https://api.tavily.com/search",
            data=payload,
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=10) as resp:
            data = json.loads(resp.read().decode("utf-8"))

        results = data.get("results", [])
        if not results:
            return f"No trend snippets returned for '{topic}' in {city}."

        return "\n".join(
            f"- [{r.get('title', 'Trend')}] {r.get('content', '')[:240]}"
            for r in results
        )
    except Exception as exc:
        return f"Trend lookup fallback ({exc}); use general regional demand context."


def run_market_intel(
    category: str,
    sku_brief: str,
    market_leader: str,
    city: str = "Bengaluru",
    demo_mode: bool = False,
) -> dict[str, Any]:
    """
    Runs a Gemini tool-calling pass using fetch_qcomm_shelf_intel and
    get_regional_demand_pulse. Always returns a safe dict and never raises.
    """
    fallback = dict(DEMO_MARKET_INTEL, city=city)

    if demo_mode:
        return fallback

    api_key = (os.getenv("GOOGLE_API_KEY") or os.getenv("GEMINI_API_KEY") or "").strip()
    if not api_key:
        return fallback

    try:
        from google import genai
        from google.genai import types

        client = genai.Client(api_key=api_key)
        tools = [fetch_qcomm_shelf_intel, get_regional_demand_pulse]

        prompt = (
            f"You are a commercial FMCG market intelligence assistant.\n"
            f"Target City: {city}\n"
            f"Category: {category}\n"
            f"Benchmark / Competitor: {market_leader or 'Category Leader'}\n"
            f"SKU Brief: {sku_brief}\n\n"
            f"Use your tools to inspect quick-commerce pricing/promos and regional demand cues "
            f"for {city}, then summarize pricing_alert, trending_keywords, recommended_hook_angle, "
            f"and shelf_snapshots concisely."
        )

        for model_name in MODEL_CANDIDATES:
            try:
                # Let Gemini call tools first (automatic tool calling in google-genai)
                tool_resp = client.models.generate_content(
                    model=model_name,
                    contents=prompt,
                    config=types.GenerateContentConfig(
                        tools=tools,
                        temperature=0.3,
                    ),
                )
                tool_summary = (tool_resp.text or "").strip()

                # Now structure cleanly into MarketIntelReport JSON
                struct_prompt = (
                    f"Convert this market research into structured JSON for city '{city}'.\n"
                    f"Research notes:\n{tool_summary}\n"
                    f"SKU brief: {sku_brief}"
                )
                struct_resp = client.models.generate_content(
                    model=model_name,
                    contents=struct_prompt,
                    config=types.GenerateContentConfig(
                        response_mime_type="application/json",
                        response_schema=MarketIntelReport,
                        temperature=0.2,
                    ),
                )
                parsed = json.loads(struct_resp.text)
                parsed["city"] = city
                parsed["data_source_note"] = f"Live tool-calling ({model_name})"
                return parsed
            except Exception:
                continue

        return fallback
    except Exception:
        return fallback


def format_brief_with_intel(sku_brief: str, intel: dict[str, Any] | None) -> str:
    """Optional helper: appends a short market context note to a brief without mutating state."""
    if not intel:
        return sku_brief
    kw = ", ".join(intel.get("trending_keywords", [])[:3])
    hook = intel.get("recommended_hook_angle", "")
    extra_parts = []
    if hook:
        extra_parts.append(f"Market angle: {hook}")
    if kw:
        extra_parts.append(f"Trending cues: {kw}")
    if not extra_parts:
        return sku_brief
    return f"{sku_brief}\n\n[Market Intel Context — {' | '.join(extra_parts)}]"


def render_market_intel_card(intel: dict[str, Any] | None) -> None:
    """Renders a compact UI card for market intel. Safe to call with None."""
    if not intel:
        return
    import streamlit as st

    with st.container(border=True):
        st.markdown(
            f"**Live Shelf & Demand Intel — {intel.get('city', 'Target Market')}** "
            f"· *{intel.get('data_source_note', '')}*"
        )
        if intel.get("pricing_alert"):
            st.markdown(f"- **Pricing & Promo Signal:** {intel['pricing_alert']}")
        if intel.get("recommended_hook_angle"):
            st.markdown(f"- **Recommended Hook Angle:** {intel['recommended_hook_angle']}")
        keywords = intel.get("trending_keywords") or []
        if keywords:
            st.markdown(f"- **Trending Keywords:** {', '.join(f'`{k}`' for k in keywords)}")
        snapshots = intel.get("shelf_snapshots") or []
        if snapshots:
            with st.expander("Quick-Commerce & Competitor Snapshots"):
                for snap in snapshots:
                    st.markdown(
                        f"- **{snap.get('competitor_or_platform', '')}** "
                        f"({snap.get('observed_price_or_pack', '')}): {snap.get('takeaway', '')}"
                    )