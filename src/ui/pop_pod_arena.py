import html as html_lib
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

    cep = html_lib.escape(str(data.get("category_entry_point", "")))
    bench_brand = html_lib.escape(str(data.get("benchmark_brand", "Market Standard")))
    pop_items = "".join(f"<li>{html_lib.escape(str(item))}</li>" for item in data.get("points_of_parity", []))
    pod_items = "".join(f"<li><strong>{html_lib.escape(str(item))}</strong></li>" for item in data.get("points_of_difference", []))

    rows_html = ""
    for row in data.get("comparison_matrix", []):
        dim = html_lib.escape(str(row.get("dimension", "")))
        mkt = html_lib.escape(str(row.get("market_standard", "")))
        sku = html_lib.escape(str(row.get("your_sku", "")))
        role = str(row.get("classification", ""))
        is_pod = "POD" in role.upper() or "DIFFERENCE" in role.upper()
        badge_cls = "bmis-role-pod" if is_pod else "bmis-role-pop"
        rows_html += f"<tr><td class='bmis-td-dim'>{dim}</td><td>{mkt}</td><td class='bmis-td-sku'>{sku}</td><td><span class='{badge_cls}'>{html_lib.escape(role)}</span></td></tr>"

    watchout = html_lib.escape(str(data.get("asci_safe_watchout", "")))
    watchout_html = f"<div class='bmis-asci-box'><span class='bmis-asci-tag'>ASCI COMPARATIVE AD GUARDRAIL</span><span>{watchout}</span></div>" if watchout else ""

    css = """
    <style>
      .bmis-cep-banner{background:linear-gradient(90deg,rgba(0,245,212,.10),rgba(18,26,36,.92));border:1px solid rgba(0,245,212,.32);border-left:4px solid #00F5D4;border-radius:12px;padding:14px 18px;margin:10px 0 18px;color:#E2E8F0;font-size:14px;}
      .bmis-cep-label{font-family:'Orbitron',sans-serif;font-size:11px;font-weight:700;color:#00F5D4;letter-spacing:1px;display:block;margin-bottom:4px;}
      .bmis-pop-pod-grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(290px,1fr));gap:18px;margin-bottom:22px;}
      .bmis-strat-card{background:linear-gradient(155deg,rgba(18,26,36,.94),rgba(11,16,23,.96));border:1px solid rgba(189,159,103,.28);border-radius:14px;padding:18px 20px;transition:transform .25s,border-color .25s;}
      .bmis-strat-card:hover{transform:translateY(-3px);border-color:#BD9F67}.bmis-strat-card.pod-edge{border-top:3px solid #BD9F67}.bmis-strat-card.pop-base{border-top:3px solid #38BDF8}
      .bmis-strat-title{font-family:'Orbitron',sans-serif;font-size:14px;font-weight:700;color:#F8FAFC;margin-bottom:4px}.bmis-strat-sub{font-family:'JetBrains Mono',monospace;font-size:11px;color:#94A3B8;margin-bottom:12px}.bmis-strat-list{margin:0;padding-left:18px;color:#E2E8F0;font-size:13.5px;line-height:1.55}.bmis-strat-list li{margin-bottom:8px}
      .bmis-matrix-wrap{background:rgba(14,20,29,.94);border:1px solid rgba(189,159,103,.30);border-radius:14px;overflow-x:auto;margin-top:8px;margin-bottom:16px}.bmis-matrix-table{width:100%;border-collapse:collapse;font-size:13px;color:#CBD5E1}.bmis-matrix-table th{background:rgba(24,34,45,.96);color:#BD9F67;font-family:'Orbitron',sans-serif;font-size:11px;text-transform:uppercase;text-align:left;padding:13px 16px;border-bottom:1px solid rgba(189,159,103,.28)}.bmis-matrix-table td{padding:13px 16px;border-bottom:1px solid rgba(148,163,184,.14);vertical-align:top}.bmis-matrix-table tr:hover td{background:rgba(189,159,103,.05)}.bmis-td-dim,.bmis-td-sku{color:#F8FAFC;font-weight:700}.bmis-td-sku{font-weight:500}
      .bmis-role-pod,.bmis-role-pop{display:inline-block;font-family:'JetBrains Mono',monospace;font-size:10.5px;font-weight:700;padding:3px 10px;border-radius:999px;white-space:nowrap}.bmis-role-pod{background:rgba(189,159,103,.18);color:#F3E3C3;border:1px solid #BD9F67}.bmis-role-pop{background:rgba(56,189,248,.14);color:#7DD3FC;border:1px solid rgba(56,189,248,.45)}
      .bmis-asci-box{background:rgba(245,158,11,.10);border:1px solid rgba(245,158,11,.42);border-left:4px solid #F59E0B;border-radius:12px;padding:13px 16px;color:#FDE68A;font-size:13px}.bmis-asci-tag{font-family:'Orbitron',sans-serif;font-size:10.5px;font-weight:700;color:#FBBF24;letter-spacing:1px;display:block;margin-bottom:4px}
    </style>
    """

    body = f"""
    <div class="bmis-cep-banner"><span class="bmis-cep-label">CATEGORY ENTRY POINT // BATTLEGROUND OCCASION</span>{cep}</div>
    <div class="bmis-pop-pod-grid">
      <div class="bmis-strat-card pop-base"><div class="bmis-strat-title">Points of Parity (POP - Table Stakes)</div><div class="bmis-strat-sub">Attributes your SKU matches for instant category credibility</div><ul class="bmis-strat-list">{pop_items}</ul></div>
      <div class="bmis-strat-card pod-edge"><div class="bmis-strat-title">Points of Difference (POD - Unfair Edge)</div><div class="bmis-strat-sub">Defensible advantages where your SKU beats the market standard</div><ul class="bmis-strat-list">{pod_items}</ul></div>
    </div>
    <div style="font-family:'Orbitron',sans-serif;font-size:15px;font-weight:700;color:#F8FAFC;margin-bottom:8px;">Head-to-Head Attribute Matrix</div>
    <div class="bmis-matrix-wrap"><table class="bmis-matrix-table"><thead><tr><th>Dimension</th><th>Market Standard ({bench_brand})</th><th>Your SKU</th><th>Strategic Role</th></tr></thead><tbody>{rows_html}</tbody></table></div>
    {watchout_html}
    """
    st.markdown(" ".join(line.strip() for line in (css + body).splitlines() if line.strip()), unsafe_allow_html=True)