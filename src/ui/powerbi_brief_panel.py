import streamlit as st

from src.agents.m0_powerbi_brief_agent import build_agentic_powerbi_brief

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


def render_powerbi_brief_builder(selected_preset_name: str, demo_mode: bool = False) -> None:
    with st.expander("Agentic Brief Builder: Power BI Semantic Tool-Calling + Kotler Framing", expanded=False):
        st.caption("Queries SKU velocity, gross margin %, and stock cover days via Power BI tools, applies Kotler framing, and writes a campaign brief.")

        c1, c2, c3, c4 = st.columns(4)
        with c1:
            channel = st.selectbox("Target Channel", CHANNELS, key="pbi_channel")
        with c2:
            region = st.selectbox("Regional Cluster", REGIONS, key="pbi_region")
        with c3:
            demand_state = st.selectbox("Kotler Demand State", DEMAND_STATES, key="kotler_demand_state")
        with c4:
            value_lever = st.selectbox("Customer Value Lever", VALUE_LEVERS, key="kotler_value_lever")

        if st.button("Pull Power BI Signals & Auto-Build Brief", width="stretch", key="btn_pbi_brief"):
            category_clean = selected_preset_name.split("(")[0].strip()
            with st.spinner("Calling Power BI semantic tools and synthesizing brief..."):
                result = build_agentic_powerbi_brief(
                    category=category_clean,
                    channel=channel,
                    region=region,
                    demand_state=demand_state,
                    value_lever=value_lever,
                    demo_mode=demo_mode,
                )
                st.session_state["sku_brief_box"] = result["synthesized_brief"]
                st.session_state["market_leader_box"] = result["recommended_benchmark"]
                st.session_state["pop_pod_leader_input"] = result["recommended_benchmark"]
                st.session_state["pbi_last_trace"] = result
                st.rerun()

        trace_bundle = st.session_state.get("pbi_last_trace")
        if trace_bundle:
            st.info(f"Commercial & Stock Guardrail Applied: {trace_bundle.get('commercial_guardrail', '')}")
            traces = trace_bundle.get("tool_trace", [])
            if traces:
                first_kpi = traces[0].get("output", {}).get("metrics", {})
                if first_kpi:
                    k1, k2, k3, k4 = st.columns(4)
                    k1.metric("Gross Margin", f"{first_kpi.get('gross_margin_pct', '--')}%")
                    k2.metric("Weekly Velocity", f"{first_kpi.get('weekly_unit_velocity', '--')} u")
                    k3.metric("Stock Cover", f"{first_kpi.get('stock_cover_days', '--')} days")
                    k4.metric("Fill Rate", f"{first_kpi.get('fill_rate_pct', '--')}%")
                with st.expander("Inspect Agent Tool-Call Trace", expanded=False):
                    st.json(traces)
