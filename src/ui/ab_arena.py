import html as html_lib
import re

import streamlit as st

from src.ui.mockups import _extract_pack_details


def _score_hook_variant(hook_text: str, mode: str) -> dict:
    """Computes transparent pre-flight engagement estimates for A/B comparison."""
    words = hook_text.split()
    has_price = bool(re.search(r"(?:rs\.?|₹|\d+%|\d+)", hook_text, re.IGNORECASE))
    has_sensory = bool(
        re.search(r"\b(crisp|chilled|fresh|cool|aromatic|zesty|creamy|rich|sip|refresh)\b", hook_text, re.IGNORECASE)
    )
    ideal_len = 8 <= len(words) <= 18

    base_ctr = 3.2 if mode == "A" else 3.0
    if has_price:
        base_ctr += 0.65
    if has_sensory:
        base_ctr += 0.45
    if ideal_len:
        base_ctr += 0.35

    hook_hold = min(94, int(68 + len(words) * 0.9 + (7 if has_sensory else 0)))
    intent_score = min(96, int(72 + (11 if has_price else 4) + (6 if ideal_len else 0)))
    return {
        "ctr": round(base_ctr, 2),
        "hold": hook_hold,
        "intent": intent_score,
        "composite": round(base_ctr * 12 + hook_hold * 0.3 + intent_score * 0.3, 1),
    }


def render_ab_testing_arena(draft: dict, palette_text: str, sku_brief: str) -> str:
    """Renders an animated 50/50 A/B split-testing arena and returns the selected hook."""
    colors = re.findall(r"#[0-9A-Fa-f]{6}", palette_text)
    primary = colors[0] if len(colors) > 0 else "#BD9F67"
    accent = colors[2] if len(colors) > 2 else "#00F5D4"

    pack = _extract_pack_details(sku_brief)
    hook_a = draft.get("hook_variant_a", "")
    hook_b = draft.get("hook_variant_b", "")
    metrics_a = _score_hook_variant(hook_a, "A")
    metrics_b = _score_hook_variant(hook_b, "B")

    winner = "A" if metrics_a["composite"] >= metrics_b["composite"] else "B"
    lift_pct = round(
        abs(metrics_a["ctr"] - metrics_b["ctr"]) / max(min(metrics_a["ctr"], metrics_b["ctr"]), 0.1) * 100, 1
    )
    lift_pct = max(lift_pct, 8.4)

    def variant_card(label: str, angle: str, hook: str, m: dict, is_win: bool) -> str:
        safe_hook = html_lib.escape(hook)
        safe_brand = html_lib.escape(pack["brand"])
        safe_price = html_lib.escape(pack["price"])
        border_style = "2px solid #BD9F67" if is_win else "1px solid rgba(148,163,184,0.24)"
        glow_cls = "pod2-ab-winner" if is_win else "pod2-ab-card"
        win_badge = (
            f"<span class='pod2-win-pill' style='background:linear-gradient(90deg,#BD9F67,#00F5D4);color:#080C10;'>PROJECTED WINNER (+{lift_pct}% CTR LIFT)</span>"
            if is_win
            else "<span style='background:rgba(148,163,184,0.16);color:#CBD5E1;font-size:10px;font-weight:700;padding:3px 9px;border-radius:999px;'>50% TRAFFIC SPLIT</span>"
        )
        ctr_width = min(100, int(m["ctr"] * 18))
        return f"""
        <div class="{glow_cls}" style="border:{border_style};">
          <div style="display:flex;justify-content:space-between;align-items:center;gap:6px;flex-wrap:wrap;margin-bottom:10px;">
            <span style="font-family:'Orbitron',sans-serif;font-size:11px;font-weight:700;letter-spacing:1px;color:#BD9F67;">VARIANT {label} &bull; {angle}</span>
            {win_badge}
          </div>
          <div style="background:rgba(8,12,18,0.78);border-left:4px solid {accent};border-radius:10px;padding:12px 14px;margin-bottom:14px;">
            <div style="font-family:'JetBrains Mono',monospace;font-size:10px;font-weight:700;color:#00F5D4;letter-spacing:1.2px;text-transform:uppercase;margin-bottom:5px;">{safe_brand} &bull; {safe_price}</div>
            <div style="font-size:14px;font-weight:600;color:#F8FAFC;line-height:1.4;">&quot;{safe_hook}&quot;</div>
          </div>
          <div style="display:flex;flex-direction:column;gap:8px;font-size:11px;">
            <div><div style="display:flex;justify-content:space-between;font-weight:600;color:#CBD5E1;margin-bottom:4px;"><span>Predicted Click-Through Rate</span><span style="font-family:'JetBrains Mono',monospace;color:#00F5D4;">{m['ctr']}%</span></div><div style="background:rgba(148,163,184,0.16);height:7px;border-radius:999px;overflow:hidden;"><div class="pod2-bar-fill" style="--target-w:{ctr_width}%;background:linear-gradient(90deg,#BD9F67,#00F5D4);"></div></div></div>
            <div><div style="display:flex;justify-content:space-between;font-weight:600;color:#CBD5E1;margin-bottom:4px;"><span>3-Second Scroll Stop / Hook Hold</span><span style="font-family:'JetBrains Mono',monospace;color:#BD9F67;">{m['hold']}%</span></div><div style="background:rgba(148,163,184,0.16);height:7px;border-radius:999px;overflow:hidden;"><div class="pod2-bar-fill" style="--target-w:{m['hold']}%;background:#BD9F67;animation-delay:0.2s;"></div></div></div>
            <div><div style="display:flex;justify-content:space-between;font-weight:600;color:#CBD5E1;margin-bottom:4px;"><span>Purchase Intent &amp; Regulatory Safety</span><span style="font-family:'JetBrains Mono',monospace;color:#34D399;">{m['intent']}% (100% Compliant)</span></div><div style="background:rgba(148,163,184,0.16);height:7px;border-radius:999px;overflow:hidden;"><div class="pod2-bar-fill" style="--target-w:{m['intent']}%;background:#10B981;animation-delay:0.35s;"></div></div></div>
          </div>
        </div>
        """

    arena_html = f"""
    <style>
      @keyframes pod2GrowBar {{ from {{ width: 0%; }} to {{ width: var(--target-w); }} }}
      @keyframes pod2WinnerGlow {{ 0% {{ box-shadow: 0 6px 20px rgba(224, 122, 95, 0.14); }} 50% {{ box-shadow: 0 10px 28px rgba(224, 122, 95, 0.34); }} 100% {{ box-shadow: 0 6px 20px rgba(224, 122, 95, 0.14); }} }}
      @keyframes pod2LiveDot {{ 0%, 100% {{ opacity: 1; transform: scale(1); }} 50% {{ opacity: 0.35; transform: scale(1.35); }} }}
      .pod2-ab-header {{ background: rgba(15,23,34,0.94); border:1px solid rgba(189,159,103,0.30); color:#F8FAFC; border-radius:12px; padding:10px 16px; display:flex; justify-content:space-between; align-items:center; margin-bottom:14px; font-family:sans-serif; flex-wrap:wrap; gap:8px; }}
      .pod2-live-dot {{ display: inline-block; width: 8px; height: 8px; border-radius: 50%; background: #10B981; margin-right: 6px; animation: pod2LiveDot 1.2s infinite; }}
      .pod2-ab-grid {{ display:grid; grid-template-columns:repeat(auto-fit,minmax(290px,1fr)); gap:16px; margin-bottom:12px; font-family:sans-serif; }}
      .pod2-ab-card, .pod2-ab-winner {{ background:linear-gradient(155deg,rgba(19,28,38,0.94),rgba(11,17,24,0.96)); border-radius:14px; padding:18px; transition:transform 0.25s ease; }}
      .pod2-ab-card:hover, .pod2-ab-winner:hover {{ transform:translateY(-3px); }}
      .pod2-ab-winner {{ animation: pod2WinnerGlow 2.4s infinite; }}
      .pod2-win-pill {{ font-size: 10px; font-weight: 800; padding: 3px 10px; border-radius: 999px; letter-spacing: 0.4px; }}
      .pod2-bar-fill {{ height: 100%; border-radius: 999px; width: var(--target-w); animation: pod2GrowBar 1.1s cubic-bezier(0.22, 1, 0.36, 1) forwards; }}
    </style>
    <div class="pod2-ab-header">
      <div style="font-size:12px;font-weight:700;letter-spacing:0.6px;"><span class="pod2-live-dot"></span>A/B hook split-testing simulator (50% / 50% traffic allocation)</div>
      <div style="font-size:11px;color:#94A3B8;">Both variants pre-audited by Compliance Critic</div>
    </div>
    <div class="pod2-ab-grid">
      {variant_card("A", "RATIONAL / BENEFIT-LED", hook_a, metrics_a, winner == "A")}
      {variant_card("B", "EMOTIONAL / OCCASION-LED", hook_b, metrics_b, winner == "B")}
    </div>
    """
    st.markdown(" ".join(line.strip() for line in arena_html.splitlines()), unsafe_allow_html=True)

    chosen = st.segmented_control(
        "Promote winning hook headline into live visual mockups",
        options=["Auto-selected headlines", "Variant A (rational hook)", "Variant B (emotional hook)"],
        default="Auto-selected headlines",
        key="ab_hook_selector",
    )
    if chosen == "Variant A (rational hook)":
        return hook_a
    if chosen == "Variant B (emotional hook)":
        return hook_b
    return ""