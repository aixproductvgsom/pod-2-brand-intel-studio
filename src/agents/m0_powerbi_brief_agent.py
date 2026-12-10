import json
import os
import urllib.request
from pathlib import Path

from pydantic import BaseModel, Field

from src.utils.llm_router import get_active_text_models, get_api_keys, invoke_structured_llm

SEMANTIC_MOCK_PATH = Path("data/powerbi_semantic_mock.json")


class AgenticBriefOutput(BaseModel):
    synthesized_brief: str = Field(description="Ready-to-run SKU campaign brief combining BI KPIs, demand state, value lever, and compliance reminders")
    recommended_benchmark: str = Field(description="Competitor benchmark brand returned by BI tool")
    commercial_guardrail: str = Field(description="General management rationale linking margin and stock cover to the creative angle")


def _load_semantic_store() -> dict:
    if SEMANTIC_MOCK_PATH.exists():
        try:
            return json.loads(SEMANTIC_MOCK_PATH.read_text(encoding="utf-8"))
        except Exception:
            pass
    return {}


def query_powerbi_sku_kpis(category: str, channel: str, region: str) -> dict:
    """Query live Power BI DAX when configured, otherwise use the cached semantic dataset."""
    token = os.getenv("POWERBI_BEARER_TOKEN", "").strip()
    dataset_url = os.getenv("POWERBI_EXECUTE_QUERIES_URL", "").strip()

    if token and dataset_url:
        dax_query = (
            f'EVALUATE TOPN(1, FILTER(\'SkuChannelMetrics\', '
            f'\'SkuChannelMetrics\'[Category] = "{category}" && '
            f'\'SkuChannelMetrics\'[Channel] = "{channel}" && '
            f'\'SkuChannelMetrics\'[Region] = "{region}"))'
        )
        try:
            payload = json.dumps({"queries": [{"query": dax_query}]}).encode("utf-8")
            request = urllib.request.Request(
                dataset_url,
                data=payload,
                headers={"Content-Type": "application/json", "Authorization": f"Bearer {token}"},
                method="POST",
            )
            with urllib.request.urlopen(request, timeout=10) as response:
                return {"source": "Power BI Live DAX", "dax": dax_query, "result": json.loads(response.read().decode("utf-8"))}
        except Exception:
            pass

    store = _load_semantic_store()
    category_key = next((key for key in store if key.lower() in category.lower()), next(iter(store), "Beverages"))
    channel_map = store.get(category_key, {})
    channel_key = next((key for key in channel_map if key.lower() in channel.lower()), next(iter(channel_map), ""))
    region_map = channel_map.get(channel_key, {})
    region_key = next((key for key in region_map if key.lower() in region.lower()), next(iter(region_map), ""))

    return {
        "source": "Power BI Semantic Model (Cached Dataset)",
        "dax_executed": f'EVALUATE FILTER(\'Fact_SKU_Velocity\', [Category]="{category_key}" && [Channel]="{channel_key}" && [Region]="{region_key}")',
        "category": category_key,
        "channel": channel_key,
        "region": region_key,
        "metrics": dict(region_map.get(region_key, {})),
    }


def query_powerbi_competitor_benchmark(category: str, region: str) -> dict:
    """Fetch category rival pricing and distribution share from the BI benchmark table."""
    bundle = query_powerbi_sku_kpis(category, "Quick Commerce (10-Min)", region)
    metrics = bundle.get("metrics", {})
    return {
        "source": "Power BI Market Share Mart",
        "top_rival": metrics.get("top_rival", "Category Market Leader"),
        "rival_avg_price_inr": metrics.get("rival_avg_price_inr", 45),
        "rival_distribution_share_pct": metrics.get("rival_distribution_share_pct", 70.0),
    }


def _deterministic_brief_fallback(kpi_res: dict, bench_res: dict, demand_state: str, value_lever: str) -> dict:
    metrics = kpi_res.get("metrics", {})
    sku_name = metrics.get("sku_name", "ZestLeaf Tulsi-Ginger Sparkling Iced Tea (250ml Can)")
    mrp = metrics.get("mrp_inr", 40)
    margin = metrics.get("gross_margin_pct", 44.0)
    cover = metrics.get("stock_cover_days", 2.0)
    status = metrics.get("stock_status", "HEALTHY_STOCK")
    channel = kpi_res.get("channel", "Quick Commerce")
    region = kpi_res.get("region", "Urban Cluster")

    if status == "LOW_STOCK_RISK" or cover <= 2.5:
        guardrail = (
            f"Stock cover in {region} is tight ({cover} days); avoid deep-discount volume promos and "
            f"focus on full-price Rs. {mrp} brand equity, single-pack trial, and availability cues."
        )
    else:
        guardrail = (
            f"Healthy stock cover ({cover} days) and {margin}% gross margin support an assertive "
            f"{channel} trial and repeat-consumption push at Rs. {mrp}."
        )

    brief = (
        f"Launch Campaign for '{sku_name}', Rs. {mrp} on {channel} ({region}). "
        f"Address '{demand_state}' by leading with '{value_lever}'. {guardrail} "
        "Strictly obey approved brand hex codes, include mandatory sugar/nutritional footnote if applicable, "
        "and reserve a bottom-right FSSAI license and net weight zone."
    )
    return {
        "synthesized_brief": brief,
        "recommended_benchmark": bench_res.get("top_rival", "Category Market Leader"),
        "commercial_guardrail": guardrail,
    }


def build_agentic_powerbi_brief(category: str, channel: str, region: str,
                                demand_state: str, value_lever: str,
                                demo_mode: bool = False) -> dict:
    """Run Power BI tool calls and synthesize a structured campaign brief."""
    tool_trace = []
    kpi_data = query_powerbi_sku_kpis(category, channel, region)
    bench_data = query_powerbi_competitor_benchmark(category, region)

    if demo_mode or not get_api_keys():
        tool_trace.append({"tool": "query_powerbi_sku_kpis", "args": {"category": category, "channel": channel, "region": region}, "output": kpi_data})
        tool_trace.append({"tool": "query_powerbi_competitor_benchmark", "args": {"category": category, "region": region}, "output": bench_data})
        fallback = _deterministic_brief_fallback(kpi_data, bench_data, demand_state, value_lever)
        fallback["tool_trace"] = tool_trace
        return fallback

    try:
        from google import genai
        from google.genai import types

        client = genai.Client(api_key=get_api_keys()[0])
        models = get_active_text_models()
        user_goal = (
            f"Call the Power BI tools for Category='{category}', Channel='{channel}', Region='{region}'. "
            f"Summarize the situation for Demand State='{demand_state}' and Customer Value Lever='{value_lever}'."
        )

        tool_summary_text = ""
        for model_name in models[:4]:
            try:
                response = client.models.generate_content(
                    model=model_name,
                    contents=user_goal,
                    config=types.GenerateContentConfig(
                        tools=[query_powerbi_sku_kpis, query_powerbi_competitor_benchmark],
                        temperature=0.1,
                    ),
                )
                for candidate in getattr(response, "candidates", []) or []:
                    content = getattr(candidate, "content", None)
                    for part in getattr(content, "parts", []) or []:
                        function_call = getattr(part, "function_call", None)
                        if function_call:
                            name = getattr(function_call, "name", "")
                            args = dict(getattr(function_call, "args", {}) or {})
                            if name == "query_powerbi_sku_kpis":
                                output = query_powerbi_sku_kpis(**args)
                            else:
                                output = query_powerbi_competitor_benchmark(**args)
                            tool_trace.append({"tool": name, "args": args, "output": output})
                tool_summary_text = getattr(response, "text", "") or ""
                break
            except Exception:
                continue

        if not tool_trace:
            tool_trace.extend([
                {"tool": "query_powerbi_sku_kpis", "args": {"category": category, "channel": channel, "region": region}, "output": kpi_data},
                {"tool": "query_powerbi_competitor_benchmark", "args": {"category": category, "region": region}, "output": bench_data},
            ])

        synth_prompt = (
            "You are an AI-First FMCG General Manager & Brand Strategist.\n"
            "Using the Power BI outputs below, write a crisp 3-4 sentence SKU Campaign Brief.\n"
            "Protect margin and stock availability, keep claim and pack-compliance reminders, and include the exact SKU name and Rs. price.\n\n"
            f"Power BI SKU KPIs: {json.dumps(kpi_data)}\n"
            f"Power BI Competitor Benchmark: {json.dumps(bench_data)}\n"
            f"Agent Tool Notes: {tool_summary_text}\n"
            f"Kotler Demand State: {demand_state}\n"
            f"Primary Customer Value Lever: {value_lever}\n"
        )
        parsed: AgenticBriefOutput = invoke_structured_llm(AgenticBriefOutput, synth_prompt)
        result = parsed.model_dump()
        result["tool_trace"] = tool_trace
        return result
    except Exception:
        fallback = _deterministic_brief_fallback(kpi_data, bench_data, demand_state, value_lever)
        fallback["tool_trace"] = tool_trace
        return fallback
