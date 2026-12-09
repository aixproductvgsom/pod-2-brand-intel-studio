import streamlit as st


def render_drafter_critic_animation(
    audit_log: list[dict],
    final_status: str,
    live_stage: str | None = None,
) -> None:
    """Animates during live execution and freezes cleanly on final PASS or FAIL."""
    total_attempts = len(audit_log)
    rejected_count = sum(1 for a in audit_log if a.get("status") == "FAIL")
    is_live = live_stage is not None
    is_passed = final_status == "PASS"
    is_failed = final_status == "FAIL" and not is_live

    stage = live_stage if is_live else ("PASS" if is_passed else "FAIL")

    rules_cls = "pod2-node pod2-yellow-active" if (is_live and stage == "RULES") else "pod2-node"
    drafter_cls = (
        "pod2-node pod2-yellow-active"
        if (is_live and stage in {"DRAFTER", "DRAFTER_REVISE"})
        else "pod2-node"
    )
    critic_cls = (
        "pod2-node pod2-yellow-active"
        if (is_live and stage in {"CRITIC", "FEEDBACK_YELLOW", "CRITIC_REAUDIT"})
        else "pod2-node"
    )

    if is_passed:
        gate_cls = "pod2-node pod2-node-pass"
        gate_bg = "#ECFDF5"
        gate_border = "#10B981"
        gate_top = "APPROVED"
        gate_title = "APPROVED PACK"
        gate_sub = "Zero Violations"
    elif is_failed:
        gate_cls = "pod2-node pod2-node-fail"
        gate_bg = "#FEF2F2"
        gate_border = "#EF4444"
        gate_top = "REJECTED"
        gate_title = "AUDIT FAILED"
        gate_sub = "Max Attempts Reached"
    else:
        gate_cls = "pod2-node"
        gate_bg = "#FEF9C3"
        gate_border = "#EAB308"
        gate_top = "PENDING"
        gate_title = "IN REVIEW"
        gate_sub = "Awaiting Pass"

    fwd_anim_cls = "pod2-line-fwd" if is_live else ""
    rev_anim_cls = "pod2-line-rev" if is_live else ""

    if is_live:
        fwd_1_color = "#EAB308" if stage == "DRAFTER" else "#1B4332"
        fwd_2_color = "#EAB308" if stage in {"CRITIC", "CRITIC_REAUDIT"} else "#1B4332"
        fwd_3_color = "#10B981" if stage == "PASS" else "#94A3B8"
        rev_active = stage in {"FEEDBACK_YELLOW", "DRAFTER_REVISE"}
        rev_color = "#EAB308" if rev_active else ("#F59E0B" if rejected_count > 0 else "#94A3B8")
        rev_width = "3.4" if rev_active else "2.2"
    elif is_passed:
        fwd_1_color = "#10B981"
        fwd_2_color = "#10B981"
        fwd_3_color = "#10B981"
        rev_color = "#F59E0B" if rejected_count > 0 else "#CBD5E1"
        rev_width = "2.2"
    else:
        fwd_1_color = "#64748B"
        fwd_2_color = "#64748B"
        fwd_3_color = "#EF4444"
        rev_color = "#EF4444" if rejected_count > 0 else "#CBD5E1"
        rev_width = "2.2"

    stage_labels = {
        "RULES": "Retrieving FSSAI & Brand Rules...",
        "DRAFTER": "Drafter generating initial multi-format pack...",
        "CRITIC": "Critic auditing draft against compliance rules...",
        "FEEDBACK_YELLOW": "Critic flagged issues -> sending yellow feedback to Drafter...",
        "DRAFTER_REVISE": "Drafter highlighted yellow: rewriting copy & layout fixes...",
        "CRITIC_REAUDIT": "Passing revised draft back to Critic for re-audit...",
        "PASS": (
            f"Healed {rejected_count} rejection cycle(s) across {total_attempts} attempt(s)"
            if rejected_count > 0
            else f"Passed on Attempt #1 ({total_attempts} attempt)"
        ),
        "FAIL": f"Stopped after {total_attempts} attempt(s) with unresolved rule violations",
    }
    loop_banner = stage_labels.get(stage, f"Completed in {total_attempts} attempt(s)")

    if is_live and stage != "PASS":
        badge_bg, badge_fg = "#EAB308", "#1F2933"
    elif is_passed:
        badge_bg, badge_fg = "#1B4332", "#FFFFFF"
    else:
        badge_bg, badge_fg = "#DC2626", "#FFFFFF"

    chips_html = ""
    for idx, entry in enumerate(audit_log):
        st_ok = entry.get("status") == "PASS"
        chip_bg = "#ECFDF5" if st_ok else "#FEF2F2"
        chip_bd = "#10B981" if st_ok else "#EF4444"
        chip_fg = "#065F46" if st_ok else "#991B1B"
        prefix = "PASS" if st_ok else "FAIL"
        rules_txt = "0 Violations" if st_ok else f"Rejected ({', '.join(entry.get('violated_rule_ids', []))})"
        chips_html += (
            f"<div class='pod2-chip' style='background:{chip_bg};border:1px solid {chip_bd};color:{chip_fg};'>"
            f"<strong>{prefix} Attempt #{entry.get('attempt', idx + 1)}:</strong> {rules_txt}"
            f"</div>"
        )

    html = f"""
    <style>
      @keyframes pod2YellowPulse {{
        0% {{ background:#FEF9C3; border-color:#EAB308; box-shadow:0 0 0 0 rgba(234,179,8,0.65); transform:translateY(0px); }}
        50% {{ background:#FEF08A; border-color:#CA8A04; box-shadow:0 0 0 11px rgba(234,179,8,0); transform:translateY(-2px); }}
        100% {{ background:#FEF9C3; border-color:#EAB308; box-shadow:0 0 0 0 rgba(234,179,8,0); transform:translateY(0px); }}
      }}
      @keyframes pod2DashForward {{ to {{ stroke-dashoffset:-24; }} }}
      @keyframes pod2DashReverse {{ to {{ stroke-dashoffset:24; }} }}
      .pod2-flow-wrap {{ background:linear-gradient(135deg,#F8FAFC 0%,#F4EFE6 100%); border:1px solid #CBD5E1; border-radius:16px; padding:18px 20px; margin-bottom:14px; font-family:sans-serif; }}
      .pod2-flow-header {{ display:flex; justify-content:space-between; align-items:center; margin-bottom:14px; flex-wrap:wrap; gap:8px; }}
      .pod2-nodes-row {{ display:grid; grid-template-columns:1fr auto 1.15fr auto 1.15fr auto 1fr; align-items:center; gap:6px; }}
      .pod2-node {{ background:#FFFFFF; border:1.5px solid #CBD5E1; border-radius:12px; padding:14px 10px; text-align:center; }}
      .pod2-yellow-active {{ background:#FEF9C3 !important; border:2px solid #EAB308 !important; animation:pod2YellowPulse 1.1s infinite; }}
      .pod2-node-pass {{ border:2px solid #10B981 !important; background:#ECFDF5 !important; box-shadow:0 4px 14px rgba(16,185,129,0.18); }}
      .pod2-node-fail {{ border:2px solid #EF4444 !important; background:#FEF2F2 !important; box-shadow:0 4px 14px rgba(239,68,68,0.16); }}
      .pod2-line-fwd {{ stroke-dasharray:6 6; animation:pod2DashForward 0.85s linear infinite; }}
      .pod2-line-rev {{ stroke-dasharray:6 6; animation:pod2DashReverse 0.95s linear infinite; }}
      .pod2-chips-row {{ display:flex; flex-wrap:wrap; gap:8px; margin-top:10px; }}
      .pod2-chip {{ font-size:12px; padding:5px 12px; border-radius:999px; }}
    </style>

    <div class="pod2-flow-wrap">
      <div class="pod2-flow-header">
        <span style="font-size:13px;font-weight:800;color:#1B4332;letter-spacing:0.4px;">AUTONOMOUS SELF-CORRECTION TELEMETRY</span>
        <span style="background:{badge_bg};color:{badge_fg};font-size:11px;font-weight:700;padding:4px 12px;border-radius:999px;">{loop_banner}</span>
      </div>

      <div class="pod2-nodes-row">
        <div class="{rules_cls}">
          <div style="font-size:16px;font-weight:700;color:#1F2933;letter-spacing:0.5px;">RULES</div>
          <div style="font-size:12px;font-weight:800;color:#1F2933;margin-top:2px;">FAISS Rules</div>
          <div style="font-size:10px;color:#64748B;">RAG Retrieval</div>
        </div>

        <svg width="34" height="20" viewBox="0 0 34 20">
          <line x1="2" y1="10" x2="28" y2="10" stroke="{fwd_1_color}" stroke-width="2.5" class="{fwd_anim_cls}"/>
          <polygon points="27,5 34,10 27,15" fill="{fwd_1_color}"/>
        </svg>

        <div class="{drafter_cls}">
          <div style="font-size:16px;font-weight:700;color:#1F2933;letter-spacing:0.5px;">DRAFT</div>
          <div style="font-size:12px;font-weight:800;color:#1F2933;margin-top:2px;">Creative Drafter</div>
          <div style="font-size:10px;color:#64748B;">Copy &amp; Multi-Format</div>
        </div>

        <svg width="38" height="20" viewBox="0 0 38 20">
          <line x1="2" y1="10" x2="32" y2="10" stroke="{fwd_2_color}" stroke-width="2.5" class="{fwd_anim_cls}"/>
          <polygon points="31,5 38,10 31,15" fill="{fwd_2_color}"/>
        </svg>

        <div class="{critic_cls}">
          <div style="font-size:16px;font-weight:700;color:#1F2933;letter-spacing:0.5px;">AUDIT</div>
          <div style="font-size:12px;font-weight:800;color:#1F2933;margin-top:2px;">Compliance Critic</div>
          <div style="font-size:10px;color:#64748B;">FSSAI / Palette Audit</div>
        </div>

        <svg width="34" height="20" viewBox="0 0 34 20">
          <line x1="2" y1="10" x2="28" y2="10" stroke="{fwd_3_color}" stroke-width="2.5" class="{fwd_anim_cls}"/>
          <polygon points="27,5 34,10 27,15" fill="{fwd_3_color}"/>
        </svg>

        <div class="{gate_cls}" style="background:{gate_bg};border-color:{gate_border};">
          <div style="font-size:16px;font-weight:700;color:#1F2933;letter-spacing:0.5px;">{gate_top}</div>
          <div style="font-size:12px;font-weight:800;color:#1F2933;margin-top:2px;">{gate_title}</div>
          <div style="font-size:10px;color:#64748B;">{gate_sub}</div>
        </div>
      </div>

      <div style="margin-top:6px;">
        <svg width="100%" height="36" viewBox="0 0 600 36" preserveAspectRatio="none">
          <path d="M 385 2 C 385 30, 215 30, 215 4" fill="none" stroke="{rev_color}"
          stroke-width="{rev_width}" stroke-dasharray="6 6" class="{rev_anim_cls}"/>
          <polygon points="210,8 215,0 220,8" fill="{rev_color}"/>
        </svg>
        <div style="text-align:center;font-size:11px;font-weight:700;color:#64748B;margin-top:-10px;">
          Self-Correction Loop: Critic routes violation feedback back to Drafter until all rules pass
        </div>
      </div>

      <div class="pod2-chips-row">{chips_html}</div>
    </div>
    """
    st.markdown(" ".join(line.strip() for line in html.splitlines()), unsafe_allow_html=True)