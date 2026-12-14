import json
import re
from pathlib import Path
from typing import Any

PROJECT_ROOT = Path(__file__).resolve().parents[2]
MOCK_PBI_FILE = PROJECT_ROOT / "data" / "powerbi_semantic_mock.json"

DEMAND_HOOKS = {
    "Irregular Demand": (
        "activate dayparted peak-window triggers (1:00 PM to 4:30 PM) to capture afternoon slump occasions"
    ),
    "Latent Demand": (
        "educate shoppers on a clean everyday upgrade over sugary or heavily processed legacy habits"
    ),
    "New Category Trial": (
        "drive first-time impulse basket trial with crisp pack-front benefit callouts and zero-friction CTAs"
    ),
    "Full / Repeat Demand": (
        "reinforce daily habit retention, multi-pack pantry stocking, and full-margin brand loyalty"
    ),
}

VALUE_ANGLES = {
    "Functional Benefit": (
        "lead with transparent active ingredients, clean formulation, and verifiable functional refreshment"
    ),
    "Emotional": (
        "spotlight an uplifting, mindful everyday pause ritual with sensory freshness"
    ),
    "10-Minute Convenience": (
        "emphasize chilled doorstep speed, single-serve portability, and sharp everyday price-pack value"
    ),
}

CHANNEL_EXECUTION = {
    "Quick Commerce (10-Min)": "Blinkit, Zepto, and Instamart in-app search banners",
    "General Trade / Kirana": "high-throughput kirana cooler visibility and beat-level retailer activation",
    "Modern Trade Supermarket": "end-cap Gondola displays and modern-trade digital shelf media",
}


def _load_semantic_store() -> dict[str, Any]:
    if MOCK_PBI_FILE.exists():
        try:
            return json.loads(MOCK_PBI_FILE.read_text(encoding="utf-8"))
        except Exception:
            pass
    return {}


def _resolve_record(category: str, channel: str, region: str) -> tuple[str, str, str, dict[str, Any]]:
    store = _load_semantic_store()
    cat_clean = (category or "Beverages").split("(")[0].strip()

    cat_key = next(
        (k for k in store if k.lower() in cat_clean.lower() or cat_clean.lower() in k.lower()),
        next(iter(store), "Beverages"),
    )
    cat_block = store.get(cat_key, {})

    chan_key = next(
        (k for k in cat_block if k.lower() == channel.lower()),
        next(iter(cat_block), channel),
    )
    chan_block = cat_block.get(chan_key, {})

    reg_key = next(
        (k for k in chan_block if k.lower() == region.lower()),
        next(iter(chan_block), region),
    )
    rec = dict(chan_block.get(reg_key, {}))

    # Dynamic fallback if a custom category preset exists in presets.py but not in JSON
    if not rec:
        sku_name = f"{cat_clean} Flagship Launch Pack"
        mrp = 40
        rival = "Category Market Leader"
        try:
            from src.ui.presets import CATEGORY_PRESETS

            matched_preset = next(
                (v for k, v in CATEGORY_PRESETS.items() if cat_clean.lower() in k.lower()),
                None,
            )
            if matched_preset:
                q_match = re.search(r"['\"]([^'\"]+)['\"]", matched_preset.get("brief", ""))
                p_match = re.search(r"(?:Rs\.?|₹)\s*(\d+)", matched_preset.get("brief", ""))
                if q_match:
                    sku_name = q_match.group(1)
                if p_match:
                    mrp = int(p_match.group(1))
                rival = matched_preset.get("market_leader", rival)
        except Exception:
            pass

        is_tight = "guwahati" in region.lower()
        rec = {
            "sku_code": "SKU-AUTO-01",
            "sku_name": sku_name,
            "mrp_inr": mrp,
            "gross_margin_pct": 44.0 if is_tight else 46.5,
            "weekly_unit_velocity": 1420 if is_tight else 3280,
            "stock_cover_days": 1.7 if is_tight else 6.4,
            "fill_rate_pct": 81.5 if is_tight else 96.5,
            "stock_status": "LOW_STOCK_RISK" if is_tight else "HEALTHY_STOCK",
            "top_rival": rival,
            "rival_avg_price_inr": mrp,
            "rival_distribution_share_pct": 72.0,
        }

    return cat_key, chan_key, reg_key, rec


def query_powerbi_sku_kpis(category: str, channel: str, region: str) -> dict[str, Any]:
    """Deterministic Power BI semantic table lookup with realistic DAX query metadata."""
    cat_key, chan_key, reg_key, rec = _resolve_record(category, channel, region)
    dax_query = (
        "EVALUATE TOPN(1, FILTER('SkuChannelMetrics', "
        f"'SkuChannelMetrics'[Category] = \"{cat_key}\" && "
        f"'SkuChannelMetrics'[Channel] = \"{chan_key}\" && "
        f"'SkuChannelMetrics'[RegionCluster] = \"{reg_key}\"), "
        "'SkuChannelMetrics'[UpdatedAt], DESC)"
    )
    return {
        "source": "PowerBI_Semantic_Model_v2 (Cached Snapshot)",
        "execution_ms": 42,
        "dax_query": dax_query,
        "dimensions": {"category": cat_key, "channel": chan_key, "region": reg_key},
        "metrics": {
            "sku_code": rec["sku_code"],
            "sku_name": rec["sku_name"],
            "mrp_inr": rec["mrp_inr"],
            "gross_margin_pct": rec["gross_margin_pct"],
            "weekly_unit_velocity": rec["weekly_unit_velocity"],
            "stock_cover_days": rec["stock_cover_days"],
            "fill_rate_pct": rec["fill_rate_pct"],
            "stock_status": rec["stock_status"],
        },
    }


def query_competitor_shelf_pricing(category: str, channel: str, region: str) -> dict[str, Any]:
    """Deterministic rival price-index & distribution lookup."""
    cat_key, chan_key, reg_key, rec = _resolve_record(category, channel, region)
    our_mrp = float(rec.get("mrp_inr", 40) or 40)
    rival_mrp = float(rec.get("rival_avg_price_inr", our_mrp) or our_mrp)
    price_idx = round((our_mrp / rival_mrp) * 100, 1) if rival_mrp else 100.0

    dax_query = (
        "EVALUATE SUMMARIZECOLUMNS('CompetitorShelfIntel'[TopRival], "
        f"FILTER('CompetitorShelfIntel', 'CompetitorShelfIntel'[Category] = \"{cat_key}\" && "
        f"'CompetitorShelfIntel'[Channel] = \"{chan_key}\"), "
        "\"RivalAvgPriceINR\", AVERAGE('CompetitorShelfIntel'[ShelfPrice]), "
        "\"RivalDistSharePct\", AVERAGE('CompetitorShelfIntel'[NumericDistPct]))"
    )
    return {
        "source": "QuickComm_Syndicated_Shelf_Feed",
        "execution_ms": 29,
        "dax_query": dax_query,
        "benchmark": {
            "top_rival": rec["top_rival"],
            "rival_avg_price_inr": rec["rival_avg_price_inr"],
            "rival_distribution_share_pct": rec["rival_distribution_share_pct"],
            "our_price_index_vs_rival_pct": price_idx,
        },
    }


def build_agentic_powerbi_brief(
    category: str,
    channel: str,
    region: str,
    demand_state: str,
    value_lever: str,
    demo_mode: bool = False,
) -> dict[str, Any]:
    """Instantly builds the Power BI tool trace, commercial guardrail, and Kotler campaign brief from JSON."""
    kpi_call = query_powerbi_sku_kpis(category, channel, region)
    comp_call = query_competitor_shelf_pricing(category, channel, region)

    m = kpi_call["metrics"]
    b = comp_call["benchmark"]

    sku_name = m["sku_name"]
    mrp = m["mrp_inr"]
    margin = m["gross_margin_pct"]
    velocity = m["weekly_unit_velocity"]
    cover = float(m["stock_cover_days"])
    fill_rate = m["fill_rate_pct"]
    rival = b["top_rival"]
    rival_share = b["rival_distribution_share_pct"]
    rival_price = b["rival_avg_price_inr"]

    demand_prefix = next((v for k, v in DEMAND_HOOKS.items() if k.lower() in demand_state.lower()), DEMAND_HOOKS["Irregular Demand"])
    value_phrase = next((v for k, v in VALUE_ANGLES.items() if k.lower() in value_lever.lower()), VALUE_ANGLES["Functional Benefit"])
    channel_touchpoint = CHANNEL_EXECUTION.get(channel, channel)

    # Dynamic Commercial & Inventory Guardrail based on stock cover threshold (< 2.5 days)
    if cover < 2.5:
        commercial_guardrail = (
            f"LOW STOCK ALERT ({cover}d cover, {fill_rate}% fill rate in {region}): "
            f"Block promotional discounting and hold strict Rs. {mrp} price realization to protect "
            f"{margin}% gross margin. Gate media spend strictly to replenished dark stores/outlets "
            f"so ad traffic does not leak to {rival} ({rival_share}% shelf share)."
        )
        spend_directive = (
            f"Maintain strict non-discounted pricing at Rs. {mrp} to safeguard the {margin}% gross margin "
            f"and geo-fence impressions strictly to stocked {region} nodes given tight {cover}-day stock cover"
        )
    else:
        commercial_guardrail = (
            f"HEALTHY INVENTORY GREENLIGHT ({cover}d cover, {fill_rate}% fill rate in {region}): "
            f"Scale high-reach visibility across {channel} at Rs. {mrp} (vs. {rival} avg Rs. {rival_price}) "
            f"to accelerate {velocity} u/week velocity while sustaining {margin}% gross margin."
        )
        spend_directive = (
            f"Scale high-frequency visibility across {region} at Rs. {mrp} backed by healthy {cover}-day "
            f"inventory cover ({fill_rate}% fill rate) to capture share from {rival} while holding {margin}% gross margin"
        )

    synthesized_brief = (
        f"Launch Campaign for '{sku_name}', Rs. {mrp} on {channel_touchpoint} ({region}). "
        f"Objective: {demand_prefix}, and {value_phrase}. "
        f"{spend_directive}. "
        f"Include mandatory nutritional/functional disclaimer footnote, approved brand hex codes, "
        f"and a reserved bottom-right FSSAI license and net weight callout zone across all formats."
    )

    tool_trace = [
        {
            "step": 1,
            "tool": "query_powerbi_sku_kpis",
            "arguments": {"category": category, "channel": channel, "region": region},
            "output": kpi_call,
        },
        {
            "step": 2,
            "tool": "query_competitor_shelf_pricing",
            "arguments": {"category": category, "channel": channel, "region": region},
            "output": comp_call,
        },
    ]

    return {
        "sku_code": m["sku_code"],
        "sku_name": sku_name,
        "recommended_benchmark": rival,
        "commercial_guardrail": commercial_guardrail,
        "synthesized_brief": synthesized_brief,
        "kpis": m,
        "tool_trace": tool_trace,
    }