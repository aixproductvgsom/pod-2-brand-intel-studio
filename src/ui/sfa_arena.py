import html as html_lib

import streamlit as st

from src.agents.m3_sfa_replenishment import generate_sfa_action_plan
from src.utils.campaign_memory import load_memories, save_outcome_memory

TERRITORY_OPTIONS = [
    "Guwahati Urban & Quick-Commerce Cluster",
    "East & North-East Regional Trade",
    "Metro Quick-Commerce & Modern Trade",
    "Tier-2 General Trade Beat",
]


def render_sfa_and_learning_section(category_name: str, current_brief: str,
                                     market_leader: str, draft: dict | None,
                                     demo_mode: bool = False) -> None:
    st.divider()
    st.subheader("Field Sales & Outlet Replenishment")
    st.caption("Connect demand signals and POP/POD positioning to stock-out alerts, reorder quantities, and rep priorities.")

    c1, c2 = st.columns([2.5, 1])
    with c1:
        territory = st.selectbox("Sales Territory / Trade Cluster", TERRITORY_OPTIONS, key="sfa_territory_select")
    with c2:
        st.markdown("<div style='height:28px;'></div>", unsafe_allow_html=True)
        run_sfa = st.button("Refresh SFA Plan", width="stretch", key="btn_generate_sfa")

    pop_pod_data = st.session_state.get("pop_pod_result")
    if run_sfa or (pop_pod_data and "sfa_plan_result" not in st.session_state and current_brief.strip()):
        with st.spinner(f"Computing outlet stock risk for {territory}..."):
            st.session_state["sfa_plan_result"] = generate_sfa_action_plan(
                sku_brief=current_brief.strip(),
                market_leader=market_leader.strip(),
                pop_pod_data=pop_pod_data,
                territory=territory,
                demo_mode=demo_mode,
            )

    plan = st.session_state.get("sfa_plan_result")
    if plan:
        signal = html_lib.escape(str(plan.get("demand_signal_summary", "")))
        focus = html_lib.escape(str(plan.get("territory_focus", territory)))
        st.markdown(
            f"<div style='background:rgba(16,24,34,.92);border:1px solid rgba(0,245,212,.30);"
            f"border-left:4px solid #00F5D4;border-radius:12px;padding:14px 18px;margin:10px 0 16px;'>"
            f"<div style='font-family:Orbitron,sans-serif;font-size:11px;font-weight:700;color:#00F5D4;'>"
            f"SFA DEMAND &amp; INVENTORY SIGNAL // {focus}</div><div style='color:#E2E8F0;font-size:13.5px;'>{signal}</div></div>",
            unsafe_allow_html=True,
        )

        outlets = plan.get("outlet_plans", [])
        if outlets:
            cols = st.columns(min(len(outlets), 3), gap="medium")
            for col, item in zip(cols, outlets):
                risk = str(item.get("stockout_risk", "MEDIUM")).upper()
                if risk == "HIGH":
                    risk_color, risk_bg = "#FCA5A5", "rgba(239,68,68,.16)"
                elif risk == "LOW":
                    risk_color, risk_bg = "#6EE7B7", "rgba(16,185,129,.16)"
                else:
                    risk_color, risk_bg = "#FDE047", "rgba(250,204,21,.16)"

                with col:
                    with st.container(border=True):
                        st.markdown(
                            f"<div style='display:flex;justify-content:space-between;align-items:center;'>"
                            f"<span style='font-family:JetBrains Mono,monospace;font-size:10.5px;color:#94A3B8;'>{html_lib.escape(str(item.get('channel_type', '')))}</span>"
                            f"<span style='background:{risk_bg};color:{risk_color};border:1px solid {risk_color};font-size:10px;padding:2px 8px;border-radius:999px;'>RISK: {risk}</span></div>",
                            unsafe_allow_html=True,
                        )
                        st.markdown(f"**{html_lib.escape(str(item.get('outlet_name', '')))}**")
                        mc1, mc2 = st.columns(2)
                        mc1.metric("Stock Cover", f"{item.get('stock_cover_days', 0)}d")
                        mc2.metric("Reorder Qty", f"{item.get('recommended_reorder_units', 0)} u")
                        st.caption(f"Visit Priority: {item.get('visit_priority', '')}")
                        st.markdown(f"**Rep Pitch:** {item.get('rep_pitch_angle', '')}")

    st.divider()
    st.subheader("Closed-Loop Outcome Memory")
    st.caption("Log actual or simulated 7-day campaign outcomes for the next Creative Drafter run.")

    hook_options = []
    if draft:
        if draft.get("hook_variant_a"):
            hook_options.append(f"Variant A: {draft['hook_variant_a']}")
        if draft.get("hook_variant_b"):
            hook_options.append(f"Variant B: {draft['hook_variant_b']}")
    if not hook_options:
        hook_options = ["Price-led rational refreshment hook"]

    with st.container(border=True):
        lc1, lc2, lc3 = st.columns([2, 1, 1])
        with lc1:
            winning_hook = st.selectbox("Winning Hook in Field Test", hook_options, key="mem_win_hook")
        with lc2:
            obs_ctr = st.number_input("Observed CTR (%)", min_value=0.5, max_value=18.0, value=4.2, step=0.1, key="mem_ctr")
        with lc3:
            sell_through = st.slider("7-Day Outlet Sell-Through (%)", min_value=20, max_value=100, value=86, key="mem_sell")

        lc4, lc5 = st.columns([1, 2.5])
        with lc4:
            units_ord = st.number_input("Replenished Units Ordered", min_value=12, max_value=5000, value=144, step=12, key="mem_units")
        with lc5:
            lesson = st.text_input(
                "Key Takeaway for Future Campaigns",
                value="Rs. price anchor + afternoon occasion cue lifted conversion while P1 restock prevented stock-outs.",
                key="mem_lesson",
            )

        if st.button("Save Outcome to Campaign Memory", type="primary", width="stretch"):
            clean_hook = winning_hook.split(": ", 1)[-1]
            save_outcome_memory(
                category=category_name,
                sku_brief=current_brief,
                winning_hook=clean_hook,
                observed_ctr_pct=obs_ctr,
                territory=territory,
                units_ordered=units_ord,
                sell_through_pct=sell_through,
                lesson_note=lesson,
            )
            st.success("Outcome saved. Future Drafter runs will include this field lesson.")

    past = load_memories()
    if past:
        with st.expander(f"View Stored Campaign Memory Bank ({len(past)} run(s))", expanded=False):
            st.dataframe(past, width="stretch", hide_index=True)
