import streamlit as st


def render_generating_button_loader() -> None:
    html = """
    <style>
      @import url('https://fonts.googleapis.com/css2?family=Poppins:wght@600&display=swap');
      .bmis-gen-btn-bar {width:100%;height:50px;background:#090D12;border:1px solid #BD9F67;border-radius:10px;display:flex;align-items:center;justify-content:center;overflow:hidden;margin:.45rem 0 .85rem 0;box-shadow:0 0 22px rgba(189,159,103,.24),inset 0 0 12px rgba(0,245,212,.08)}
      .bmis-gen-wrapper {position:relative;display:flex;align-items:center;justify-content:center;height:50px;width:240px;font-family:"Orbitron","Poppins",sans-serif;font-size:1.12em;font-weight:700;letter-spacing:1.5px;color:#fff}
      .bmis-gen-loader {position:absolute;inset:0;z-index:1;background:transparent;-webkit-mask:repeating-linear-gradient(90deg,transparent 0,transparent 6px,#000 7px,#000 8px);mask:repeating-linear-gradient(90deg,transparent 0,transparent 6px,#000 7px,#000 8px)}
      .bmis-gen-loader::after {content:"";position:absolute;inset:0;background-image:radial-gradient(circle at 50% 50%,#BD9F67 0,transparent 50%),radial-gradient(circle at 45% 45%,#00F5D4 0,transparent 45%),radial-gradient(circle at 55% 55%,#38BDF8 0,transparent 45%),radial-gradient(circle at 45% 55%,#10B981 0,transparent 45%),radial-gradient(circle at 55% 45%,#F59E0B 0,transparent 45%);-webkit-mask:radial-gradient(circle at 50% 50%,transparent 0,transparent 10%,#000 25%);mask:radial-gradient(circle at 50% 50%,transparent 0,transparent 10%,#000 25%);animation:bmis-gen-transform 2s infinite alternate,bmis-gen-opacity 4s infinite}
      @keyframes bmis-gen-transform {0%{transform:translate(-55%)}100%{transform:translate(55%)}} @keyframes bmis-gen-opacity {0%,100%{opacity:0}15%{opacity:1}65%{opacity:0}}
      .bmis-gen-letter {display:inline-block;opacity:0;animation:bmis-gen-letter-anim 4s infinite linear;z-index:2}
      .bmis-gen-letter:nth-child(1){animation-delay:.1s}.bmis-gen-letter:nth-child(2){animation-delay:.205s}.bmis-gen-letter:nth-child(3){animation-delay:.31s}.bmis-gen-letter:nth-child(4){animation-delay:.415s}.bmis-gen-letter:nth-child(5){animation-delay:.521s}.bmis-gen-letter:nth-child(6){animation-delay:.626s}.bmis-gen-letter:nth-child(7){animation-delay:.731s}.bmis-gen-letter:nth-child(8){animation-delay:.837s}.bmis-gen-letter:nth-child(9){animation-delay:.942s}.bmis-gen-letter:nth-child(10){animation-delay:1.047s}
      @keyframes bmis-gen-letter-anim {0%{opacity:0}5%{opacity:1;text-shadow:0 0 8px #00F5D4;transform:scale(1.1) translateY(-2px)}20%{opacity:.25}100%{opacity:0}}
    </style>
    <div class="bmis-gen-btn-bar"><div class="bmis-gen-wrapper"><span class="bmis-gen-letter">G</span><span class="bmis-gen-letter">e</span><span class="bmis-gen-letter">n</span><span class="bmis-gen-letter">e</span><span class="bmis-gen-letter">r</span><span class="bmis-gen-letter">a</span><span class="bmis-gen-letter">t</span><span class="bmis-gen-letter">i</span><span class="bmis-gen-letter">n</span><span class="bmis-gen-letter">g</span><div class="bmis-gen-loader"></div></div></div>
    """
    st.markdown(" ".join(line.strip() for line in html.splitlines() if line.strip()), unsafe_allow_html=True)


def render_drafter_critic_animation(audit_log: list[dict], final_status: str, live_stage: str | None = None) -> None:
    total_attempts = len(audit_log)
    rejected_count = sum(1 for entry in audit_log if entry.get("status") == "FAIL")
    is_live = live_stage is not None
    is_passed = final_status == "PASS"
    is_failed = final_status == "FAIL" and not is_live
    stage = live_stage if is_live else ("PASS" if is_passed else "FAIL")

    rules_cls = "pod2-node pod2-yellow-active" if (is_live and stage == "RULES") else "pod2-node"
    drafter_cls = "pod2-node pod2-yellow-active" if (is_live and stage in {"DRAFTER", "DRAFTER_REVISE"}) else "pod2-node"
    critic_cls = "pod2-node pod2-yellow-active" if (is_live and stage in {"CRITIC", "FEEDBACK_YELLOW", "CRITIC_REAUDIT"}) else "pod2-node"

    if is_passed:
        gate_cls, gate_top, gate_title, gate_sub, gate_color = "pod2-node pod2-node-pass", "APPROVED", "APPROVED PACK", "Zero Violations", "#34D399"
    elif is_failed:
        gate_cls, gate_top, gate_title, gate_sub, gate_color = "pod2-node pod2-node-fail", "REJECTED", "AUDIT FAILED", "Max Attempts Reached", "#F87171"
    else:
        gate_cls, gate_top, gate_title, gate_sub, gate_color = "pod2-node pod2-node-pending", "PENDING", "IN REVIEW", "Awaiting Pass", "#FACC15"

    fwd_anim_cls = "pod2-line-fwd" if is_live else ""
    rev_anim_cls = "pod2-line-rev" if is_live else ""
    if is_live:
        fwd_1_color = "#FACC15" if stage == "DRAFTER" else "#00F5D4"
        fwd_2_color = "#FACC15" if stage in {"CRITIC", "CRITIC_REAUDIT"} else "#00F5D4"
        fwd_3_color = "#10B981" if stage == "PASS" else "#475569"
        rev_active = stage in {"FEEDBACK_YELLOW", "DRAFTER_REVISE"}
        rev_color = "#FACC15" if rev_active else ("#F59E0B" if rejected_count > 0 else "#475569")
        rev_width = "3.4" if rev_active else "2.2"
    elif is_passed:
        fwd_1_color = fwd_2_color = fwd_3_color = "#10B981"
        rev_color = "#F59E0B" if rejected_count > 0 else "#334155"
        rev_width = "2.2"
    else:
        fwd_1_color = fwd_2_color = "#64748B"
        fwd_3_color = "#EF4444"
        rev_color = "#EF4444" if rejected_count > 0 else "#334155"
        rev_width = "2.2"

    stage_labels = {
        "RULES": "Retrieving FSSAI & Brand Rules...", "DRAFTER": "Drafter synthesizing multi-format creative pack...", "CRITIC": "Critic auditing draft against compliance rules...",
        "FEEDBACK_YELLOW": "Critic flagged violations -> routing yellow feedback to Drafter...", "DRAFTER_REVISE": "Drafter active: patching copy & layout violations...", "CRITIC_REAUDIT": "Routing revised pack back to Critic for re-audit...",
        "PASS": f"Healed {rejected_count} rejection cycle(s) across {total_attempts} attempt(s)" if rejected_count > 0 else f"Passed cleanly on Attempt #1 ({total_attempts} attempt)",
        "FAIL": f"Halted after {total_attempts} attempt(s) with unresolved rule violations",
    }
    loop_banner = stage_labels.get(stage, f"Completed in {total_attempts} attempt(s)")
    if is_live and stage != "PASS": badge_bg, badge_fg, badge_bd = "rgba(250,204,21,.18)", "#FEF08A", "#FACC15"
    elif is_passed: badge_bg, badge_fg, badge_bd = "rgba(16,185,129,.18)", "#6EE7B7", "#10B981"
    else: badge_bg, badge_fg, badge_bd = "rgba(239,68,68,.18)", "#FCA5A5", "#EF4444"

    chips_html = ""
    for idx, entry in enumerate(audit_log):
        st_ok = entry.get("status") == "PASS"
        chip_bg = "rgba(16,185,129,.14)" if st_ok else "rgba(239,68,68,.14)"
        chip_bd = "#10B981" if st_ok else "#EF4444"
        chip_fg = "#6EE7B7" if st_ok else "#FCA5A5"
        prefix = "PASS" if st_ok else "FAIL"
        rules_txt = "0 Violations" if st_ok else f"Rejected ({', '.join(entry.get('violated_rule_ids', []))})"
        chips_html += f"<div class='pod2-chip' style='background:{chip_bg};border:1px solid {chip_bd};color:{chip_fg};'><strong>{prefix} Attempt #{entry.get('attempt', idx + 1)}:</strong> {rules_txt}</div>"

    full_html = f"""
    <style>
      @keyframes pod2YellowPulse {{0%{{background:rgba(250,204,21,.16)!important;border-color:#FACC15!important;box-shadow:0 0 0 0 rgba(250,204,21,.55);transform:translateY(0)}}50%{{background:rgba(250,204,21,.28)!important;border-color:#FDE047!important;box-shadow:0 0 20px 4px rgba(250,204,21,.28);transform:translateY(-2px)}}100%{{background:rgba(250,204,21,.16)!important;border-color:#FACC15!important;box-shadow:0 0 0 0 rgba(250,204,21,0);transform:translateY(0)}}}}
      @keyframes pod2DashForward {{to{{stroke-dashoffset:-24}}}} @keyframes pod2DashReverse {{to{{stroke-dashoffset:24}}}}
      .pod2-flow-wrap {{background:linear-gradient(145deg,rgba(16,23,32,.96),rgba(10,15,22,.96))!important;border:1px solid rgba(189,159,103,.34)!important;border-radius:16px;padding:18px 20px;margin:12px 0 16px;box-shadow:0 12px 32px rgba(0,0,0,.42)}}
      .pod2-flow-header {{display:flex;justify-content:space-between;align-items:center;margin-bottom:16px;flex-wrap:wrap;gap:8px}} .pod2-nodes-row {{display:grid;grid-template-columns:1fr auto 1.15fr auto 1.15fr auto 1fr;align-items:center;gap:6px}}
      .pod2-node {{background:rgba(20,29,40,.92)!important;border:1.5px solid rgba(148,163,184,.28)!important;border-radius:12px;padding:14px 10px;text-align:center}} .pod2-node-pending {{border-color:rgba(250,204,21,.48)!important}} .pod2-yellow-active {{animation:pod2YellowPulse 1.1s infinite!important}}
      .pod2-node-pass {{border:2px solid #10B981!important;background:rgba(16,185,129,.16)!important}} .pod2-node-fail {{border:2px solid #EF4444!important;background:rgba(239,68,68,.16)!important}}
      .pod2-line-fwd {{stroke-dasharray:6 6;animation:pod2DashForward .85s linear infinite}} .pod2-line-rev {{stroke-dasharray:6 6;animation:pod2DashReverse .95s linear infinite}} .pod2-chips-row {{display:flex;flex-wrap:wrap;gap:8px;margin-top:12px}} .pod2-chip {{font-family:'JetBrains Mono',monospace;font-size:11.5px;padding:5px 12px;border-radius:999px}}
    </style>
    <div class="pod2-flow-wrap">
      <div class="pod2-flow-header"><span style="font-family:'Orbitron',sans-serif;font-size:12.5px;font-weight:800;color:#BD9F67;letter-spacing:1.2px">AUTONOMOUS SELF-CORRECTION TELEMETRY</span><span style="background:{badge_bg};color:{badge_fg};border:1px solid {badge_bd};font-family:'JetBrains Mono',monospace;font-size:11px;font-weight:700;padding:4px 12px;border-radius:999px">{loop_banner}</span></div>
      <div class="pod2-nodes-row">
        <div class="{rules_cls}"><div style="font-family:'Orbitron',sans-serif;font-size:14px;font-weight:700;color:#00F5D4">RULES</div><div style="font-size:12px;font-weight:700;color:#F8FAFC;margin-top:3px">FAISS Vector RAG</div><div style="font-family:'JetBrains Mono',monospace;font-size:10px;color:#CBD5E1">Rule Retrieval</div></div>
        <svg width="34" height="20" viewBox="0 0 34 20"><line x1="2" y1="10" x2="28" y2="10" stroke="{fwd_1_color}" stroke-width="2.5" class="{fwd_anim_cls}"/><polygon points="27,5 34,10 27,15" fill="{fwd_1_color}"/></svg>
        <div class="{drafter_cls}"><div style="font-family:'Orbitron',sans-serif;font-size:14px;font-weight:700;color:#BD9F67">DRAFT</div><div style="font-size:12px;font-weight:700;color:#F8FAFC;margin-top:3px">Creative Drafter</div><div style="font-family:'JetBrains Mono',monospace;font-size:10px;color:#CBD5E1">Copy &amp; Multi-Format</div></div>
        <svg width="38" height="20" viewBox="0 0 38 20"><line x1="2" y1="10" x2="32" y2="10" stroke="{fwd_2_color}" stroke-width="2.5" class="{fwd_anim_cls}"/><polygon points="31,5 38,10 31,15" fill="{fwd_2_color}"/></svg>
        <div class="{critic_cls}"><div style="font-family:'Orbitron',sans-serif;font-size:14px;font-weight:700;color:#FACC15">AUDIT</div><div style="font-size:12px;font-weight:700;color:#F8FAFC;margin-top:3px">Compliance Critic</div><div style="font-family:'JetBrains Mono',monospace;font-size:10px;color:#CBD5E1">FSSAI / Palette Gate</div></div>
        <svg width="34" height="20" viewBox="0 0 34 20"><line x1="2" y1="10" x2="28" y2="10" stroke="{fwd_3_color}" stroke-width="2.5" class="{fwd_anim_cls}"/><polygon points="27,5 34,10 27,15" fill="{fwd_3_color}"/></svg>
        <div class="{gate_cls}"><div style="font-family:'Orbitron',sans-serif;font-size:14px;font-weight:700;color:{gate_color}">{gate_top}</div><div style="font-size:12px;font-weight:700;color:#F8FAFC;margin-top:3px">{gate_title}</div><div style="font-family:'JetBrains Mono',monospace;font-size:10px;color:#CBD5E1">{gate_sub}</div></div>
      </div>
      <div style="margin-top:8px"><svg width="100%" height="36" viewBox="0 0 600 36" preserveAspectRatio="none"><path d="M 385 2 C 385 30, 215 30, 215 4" fill="none" stroke="{rev_color}" stroke-width="{rev_width}" stroke-dasharray="6 6" class="{rev_anim_cls}"/><polygon points="210,8 215,0 220,8" fill="{rev_color}"/></svg><div style="text-align:center;font-family:'JetBrains Mono',monospace;font-size:10.5px;color:#CBD5E1;margin-top:-10px">Self-Correction Loop: Critic routes violation telemetry back to Drafter until zero rules fail</div></div>
      <div class="pod2-chips-row">{chips_html}</div>
    </div>
    """
    st.markdown(" ".join(line.strip() for line in full_html.splitlines() if line.strip()), unsafe_allow_html=True)
