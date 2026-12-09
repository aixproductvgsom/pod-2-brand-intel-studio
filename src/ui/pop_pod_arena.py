import streamlit as st

from src.agents.m2_pop_pod import generate_pop_pod_analysis


def render_pop_pod_section(default_leader: str, current_brief: str, demo_mode: bool = False) -> None:
    st.divider()
    st.subheader("Market Standard Benchmark: Points of Parity (POP) vs. Points of Difference (POD)")
    st.caption(
        "Head-to-head strategic comparison of your generated SKU against the category market leader."
    )

    c1, c2 = st.columns([2.5, 1])
    with c1:
        leader_input = st.text_input(
            "Market Standard Benchmark Brand",
            value=default_leader,
            placeholder="e.g., Coca-Cola & Pepsi, Lay's India, Amul, Nescafé...",
            key="pop_pod_leader_input",
        )
    with c2:
        st.markdown("<div style='height:28px;'></div>", unsafe_allow_html=True)
        rerun_bench = st.button("Re-Benchmark Brand", use_container_width=True)

    if rerun_bench:
        if not leader_input.strip() or not current_brief.strip():
            st.warning("Fill in both your SKU brief and a market benchmark brand.")
        else:
            with st.spinner(f"Benchmarking against {leader_input.strip()}..."):
                st.session_state["pop_pod_result"] = generate_pop_pod_analysis(
                    current_brief.strip(),
                    leader_input.strip(),
                    demo_mode=demo_mode,
                )

    data = st.session_state.get("pop_pod_result")
    if not data:
        return

    st.info(f"**Category Entry Point (Battleground Occasion):** {data.get('category_entry_point', '')}")

    col_pop, col_pod = st.columns(2, gap="medium")
    with col_pop:
        with st.container(border=True):
            st.markdown("#### Points of Parity (POP — Table Stakes)")
            st.caption("Attributes your SKU matches so shoppers treat it as a credible category option:")
            for item in data.get("points_of_parity", []):
                st.markdown(f"- {item}")

    with col_pod:
        with st.container(border=True):
            st.markdown("#### Points of Difference (POD — Your Unfair Edge)")
            st.caption("Attributes where your SKU beats the market standard:")
            for item in data.get("points_of_difference", []):
                st.markdown(f"- **{item}**")

    st.markdown("#### Head-to-Head Attribute Matrix")
    matrix = data.get("comparison_matrix", [])
    if matrix:
        st.dataframe(
            [
                {
                    "Dimension": row.get("dimension", ""),
                    f"Market Standard ({data.get('benchmark_brand', 'Leader')})": row.get("market_standard", ""),
                    "Your SKU": row.get("your_sku", ""),
                    "Strategic Role": row.get("classification", ""),
                }
                for row in matrix
            ],
            use_container_width=True,
            hide_index=True,
        )

    watchout = data.get("asci_safe_watchout", "")
    if watchout:
        st.warning(f"**ASCI Comparative Ad Guardrail:** {watchout}")