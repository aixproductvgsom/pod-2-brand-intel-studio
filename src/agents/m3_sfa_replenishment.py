import re
from typing import List, Literal

from pydantic import BaseModel, Field

from src.utils.llm_router import get_api_keys, invoke_structured_llm


class OutletActionPlan(BaseModel):
    outlet_name: str
    channel_type: str
    stock_cover_days: float
    stockout_risk: Literal["HIGH", "MEDIUM", "LOW"]
    recommended_reorder_units: int
    visit_priority: Literal["P1 - Immediate", "P2 - Scheduled", "P3 - Monitor"]
    rep_pitch_angle: str


class SfaExecutionPlan(BaseModel):
    territory_focus: str
    demand_signal_summary: str
    outlet_plans: List[OutletActionPlan]
    field_execution_checklist: List[str]
    learning_feedback_loop: str


def _extract_sku_name(sku_brief: str) -> str:
    quoted = re.search(r"['\"]([^'\"]+)['\"]", sku_brief)
    return re.sub(r"\([^)]*\)", "", quoted.group(1)).strip() if quoted else "Featured Launch SKU"


def _build_default_sfa_plan(sku_brief: str, market_leader: str, pop_pod_data: dict | None, territory: str) -> dict:
    sku_name = _extract_sku_name(sku_brief)
    leader = (market_leader or "").strip() or "category incumbents"
    pod_edge = pop_pod_data.get("points_of_difference", [""])[0] if pop_pod_data else ""

    return {
        "territory_focus": territory,
        "demand_signal_summary": f"Repeat pull for {sku_name} is outpacing beat visits in {territory}, increasing stock-out risk during peak hours.",
        "outlet_plans": [
            {
                "outlet_name": f"{territory} - High-Footfall Kirana & Chiller",
                "channel_type": "General Trade / Chiller",
                "stock_cover_days": 1.2,
                "stockout_risk": "HIGH",
                "recommended_reorder_units": 48,
                "visit_priority": "P1 - Immediate",
                "rep_pitch_angle": f"Replenish {sku_name} before peak periods to prevent lost sales to {leader}; highlight {pod_edge or 'clean formulation and repeat velocity'}.",
            },
            {
                "outlet_name": f"{territory} - Quick-Commerce Dark Store Pod",
                "channel_type": "Quick Commerce",
                "stock_cover_days": 2.4,
                "stockout_risk": "MEDIUM",
                "recommended_reorder_units": 72,
                "visit_priority": "P2 - Scheduled",
                "rep_pitch_angle": "Protect 95% availability on 10-minute delivery slots so digital ad spend converts cleanly.",
            },
            {
                "outlet_name": f"{territory} - Neighborhood Modern Trade",
                "channel_type": "Modern Trade",
                "stock_cover_days": 5.6,
                "stockout_risk": "LOW",
                "recommended_reorder_units": 36,
                "visit_priority": "P3 - Monitor",
                "rep_pitch_angle": "Audit eye-level shelf facings and ensure compliant FSSAI/net-weight pack visibility.",
            },
        ],
        "field_execution_checklist": [
            f"Dispatch P1 replenishment alerts for outlets under 2.0 days of stock cover on {sku_name}.",
            "Sync ad intensity with outlet and dark-store availability.",
            "Capture actual order units and 7-day sell-through for campaign learning.",
        ],
        "learning_feedback_loop": "Logged order acceptance, CTR, and sell-through feed future creative briefs and hooks.",
    }


def generate_sfa_action_plan(sku_brief: str, market_leader: str,
                             pop_pod_data: dict | None = None,
                             territory: str = "Guwahati Urban & Quick-Commerce Cluster",
                             demo_mode: bool = False) -> dict:
    if demo_mode or not get_api_keys():
        return _build_default_sfa_plan(sku_brief, market_leader, pop_pod_data, territory)

    pod_context = ""
    if pop_pod_data:
        pods = "; ".join(pop_pod_data.get("points_of_difference", [])[:3])
        pops = "; ".join(pop_pod_data.get("points_of_parity", [])[:3])
        pod_context = f"Points of Parity: {pops}\nPoints of Difference: {pods}\n"

    prompt = (
        "You are a Field Sales & Trade Strategy Engine. Create a 3-outlet replenishment and rep execution plan.\n"
        "Keep rep pitches practical, compliant, and free of medical cure claims or rival disparagement.\n\n"
        f"Territory: {territory}\nSKU Brief: {sku_brief}\nCompetitor Benchmark: {market_leader}\n{pod_context}"
    )
    try:
        plan: SfaExecutionPlan = invoke_structured_llm(SfaExecutionPlan, prompt)
        return plan.model_dump()
    except Exception:
        return _build_default_sfa_plan(sku_brief, market_leader, pop_pod_data, territory)
