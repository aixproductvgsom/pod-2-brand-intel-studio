import html as html_lib
import time
from typing import Callable

import streamlit as st

from src.agents.m0_powerbi_brief_agent import build_agentic_powerbi_brief
from src.ui.presets import CATEGORY_PRESETS

DEMAND_STATES = [
    "Irregular Demand (Afternoon Slump / Time-of-Day Peak)",
    "Latent Demand (Healthier Everyday Upgrade vs. Sugary/Fried Habits)",
    "New Category Trial (First-Time Quick-Commerce Impulse)",
    "Full / Repeat Demand (Habit Retention & Margin Protection)",
]

VALUE_LEVERS = [
    "Functional Benefit & Clean Formulation",
    "Emotional / Mindful Break Occasion",
    "10-Minute Convenience & Price-Pack Value",
]

CHANNELS = [
    "Quick Commerce (10-Min)",
    "General Trade / Kirana",
    "Modern Trade Supermarket",
]

REGIONS = [
    "Guwahati Urban Cluster",
    "Metro Dark Stores",
]


def _keep_pbi_open() -> None:
    st.session_state["pbi_expander_open"] = True


def _on_pbi_category_change() -> None:
    st.session_state["pbi_expander_open"] = True
    chosen = st.session_state["pbi_category_picker"]
    preset = CATEGORY_PRESETS[chosen]
    st.session_state["category_preset_select"] = chosen
    st.session_state["sku_brief_box"] = preset["brief"]
    st.session_state["brand_palette_box"] = preset["palette"]
    st.session_state["_persisted_palette"] = preset["palette"]
    st.session_state["market_leader_box"] = preset["market_leader"]
    st.session_state["pop_pod_leader_input"] = preset["market_leader"]
    st.session_state.pop("pbi_last_trace", None)
    st.session_state.pop("custom_uploaded_uri", None)


def render_powerbi_brief_builder(
    selected_preset_name: str,
    demo_mode: bool = False,
    on_stage_change: Callable[[int | None], None] | None = None,
) -> None:
    preset_keys = list(CATEGORY_PRESETS.keys())
    if "pbi_category_picker" not in st.session_state:
        st.session_state["pbi_category_picker"] = (
            selected_preset_name if selected_preset_name in preset_keys else preset_keys[0]
        )

    with st.expander(
        "⚡ Agentic Brief Builder: Power BI Semantic Tool-Calling + Kotler Framing",
        expanded=st.session_state.get("pbi_expander_open", False),
    ):
        st.caption(
            "Queries SKU velocity, gross margin %, and stock cover days via Power BI tools, "
            "applies Kotler framing, and writes a commercially grounded campaign brief."
        )

        chosen_cat = st.selectbox(
            "Target FMCG Category / Launch SKU",
            preset_keys,
            key="pbi_category_picker",
            on_change=_on_pbi_category_change,
        )

        c1, c2, c3, c4 = st.columns(4)
        with c1:
            channel = st.selectbox("Target Channel", CHANNELS, key="pbi_channel", on_change=_keep_pbi_open)
        with c2:
            region = st.selectbox("Regional Cluster", REGIONS, key="pbi_region", on_change=_keep_pbi_open)
        with c3:
            demand_state = st.selectbox("Kotler Demand State", DEMAND_STATES, key="kotler_demand_state", on_change=_keep_pbi_open)
        with c4:
            value_lever = st.selectbox("Customer Value Lever", VALUE_LEVERS, key="kotler_value_lever", on_change=_keep_pbi_open)

        if st.button(
            "Pull Power BI Signals & Auto-Build Brief",
            use_container_width=True,
            key="btn_pbi_brief",
            on_click=_keep_pbi_open,
        ):
            if on_stage_change is not None:
                on_stage_change(1)

            cat_clean = chosen_cat.split("(")[0].strip()
            with st.spinner(f"Calling Power BI semantic tools for {cat_clean}..."):
                time.sleep(1.2)
                res = build_agentic_powerbi_brief(
                    category=cat_clean,
                    channel=channel,
                    region=region,
                    demand_state=demand_state,
                    value_lever=value_lever,
                    demo_mode=demo_mode,
                )
                st.session_state["category_preset_select"] = chosen_cat
                st.session_state["brand_palette_box"] = CATEGORY_PRESETS[chosen_cat]["palette"]
                st.session_state["_persisted_palette"] = CATEGORY_PRESETS[chosen_cat]["palette"]
                st.session_state["sku_brief_box"] = res["synthesized_brief"]
                st.session_state["market_leader_box"] = res["recommended_benchmark"]
                st.session_state["pop_pod_leader_input"] = res["recommended_benchmark"]
                st.session_state["pbi_last_trace"] = res

            if on_stage_change is not None:
                on_stage_change(None)
            st.rerun()

        trace_bundle = st.session_state.get("pbi_last_trace")
        if trace_bundle:
            guardrail_txt = html_lib.escape(str(trace_bundle.get("commercial_guardrail", "")))
            st.markdown(
                f"<div style='background:rgba(15,24,36,0.94);border:1px solid rgba(0,245,212,0.32);"
                f"border-left:4px solid #00F5D4;border-radius:10px;padding:12px 16px;margin:8px 0 14px 0;'>"
                f"<span style='font-family:\"Orbitron\",sans-serif;font-size:10.5px;font-weight:700;"
                f"color:#00F5D4;letter-spacing:0.8px;'>COMMERCIAL &amp; STOCK GUARDRAIL APPLIED: </span>"
                f"<span style='color:#E2E8F0;font-size:13.5px;'>{guardrail_txt}</span></div>",
                unsafe_allow_html=True,
            )
            traces = trace_bundle.get("tool_trace", [])
            if traces:
                first_kpi = traces[0].get("output", {}).get("metrics", {})
                if first_kpi:
                    k1, k2, k3, k4 = st.columns(4)
                    k1.metric("Gross Margin", f"{first_kpi.get('gross_margin_pct', '--')}%")
                    k2.metric("Weekly Velocity", f"{first_kpi.get('weekly_unit_velocity', '--')} u")
                    k3.metric("Stock Cover", f"{first_kpi.get('stock_cover_days', '--')} days")
                    k4.metric("Fill Rate", f"{first_kpi.get('fill_rate_pct', '--')}%")
                with st.expander("Inspect Agent Tool-Call Trace (DAX & JSON Output)", expanded=False):
                    st.json(traces)