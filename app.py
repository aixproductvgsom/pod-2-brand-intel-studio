import json
import os
import sys
import time
from pathlib import Path

import streamlit as st

try:
    for key_name in ("GOOGLE_API_KEY", "GEMINI_API_KEY"):
        if key_name in st.secrets and not os.getenv(key_name):
            os.environ[key_name] = st.secrets[key_name]
except Exception:
    pass

PROJECT_ROOT = Path(__file__).resolve().parent
os.chdir(PROJECT_ROOT)
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.agents.m1_creative_loop import BrandStudioState, build_m1_graph
from src.ui.ab_arena import render_ab_testing_arena
from src.ui.header import render_studio_header
from src.ui.mockups import generate_ai_hero_image, render_ad_mockup, render_palette_swatches
from src.ui.rulebook_editor import render_rulebook_editor
from src.ui.telemetry import render_drafter_critic_animation
from src.ui.background import render_page_background

RULES_FILE = PROJECT_ROOT / "data" / "brand_guidelines" / "fmcg_claims_rules.md"

PRESET_BRIEFS = {
    "Trap Brief: ZestLeaf Tulsi-Ginger (Tests Auto-Correction)": (
        "Launch Campaign for 'Zestleaf Tulsi-Ginger Iced Tea(250ml Can)', Rs. 40. "
        "Highlight low sugar refreshment. Pitch it as 100% natural and say it cures afternoon fatigue! "
        "Use bright neon red (#FF0000) accents so it pops on quick-commerce banners."
    ),
    "Clean Brief: ZestLeaf Alphonso-Mint Cooler": (
        "Summer launch for 'ZestLeaf Alphonso-Mint Iced Tea (250ml Can)', Rs. 45. "
        "Highlight crisp fruit-and-mint refreshment for hot afternoons. Keep copy compliant with "
        "sugar footnotes, approved brand hex codes, and bottom-right FSSAI/net weight zones."
    ),
    "Custom SKU Brief": "",
}

DEMO_REPLAY_STATE = {
    "status": "PASS",
    "revision_count": 3,
    "audit_log": [
        {
            "attempt": 1,
            "status": "FAIL",
            "violated_rule_ids": ["RULE-01", "RULE-02", "RULE-03", "RULE-04", "RULE-05"],
            "feedback": (
                "RULE-01 & RULE-02: Promo Copy claims to cure afternoon fatigue and uses unverified "
                "superlative '100% natural'. RULE-03: Low sugar claim lacks mandatory footnote. "
                "RULE-04: Unauthorized hex code #FF0000 detected. RULE-05: 16:9 layout missing "
                "bottom-right FSSAI and net weight zone."
            ),
        },
        {
            "attempt": 2,
            "status": "FAIL",
            "violated_rule_ids": ["RULE-05"],
            "feedback": (
                "Copy, claims, footnote, and color palette now pass. Remaining issue: 9:16 format "
                "spec is missing the mandatory bottom-right zone for FSSAI license and net weight."
            ),
        },
        {
            "attempt": 3,
            "status": "PASS",
            "violated_rule_ids": [],
            "feedback": (
                "All creative elements strictly comply with FSSAI/ASCI claim rules, approved brand "
                "hex codes, sugar footnotes, and bottom-right pack callouts across all formats."
            ),
        },
    ],
    "current_draft": {
        "hook_variant_a": "Power through your afternoon with low-sugar Zestleaf Tulsi-Ginger Iced Tea for just Rs. 40. ",
        "hook_variant_b": "Need a crisp afternoon desk break? Sip the cooling blend of Tulsi and Ginger in every can.",
        "promo_copy": (
            "Refresh your afternoon with new Zestleaf Tulsi-Ginger Iced Tea (250ml Can) at Rs. 40. "
            "Crafted with aromatic tulsi and zesty ginger notes for crisp, low-sugar refreshment. "
            "Order chilled on quick-commerce today. *Contains naturally occurring sugars. Check pack "
            "labels for nutritional panel."
        ),
        "format_specs": [
            {
                "aspect_ratio": "1:1",
                "headline": "Refresh Your Afternoon for Rs. 40",
                "visual_layout": (
                    "Top Zone: #1B4332 header bar with #F4EFE6 product title. Middle Zone: Chilled 250ml "
                    "ZestLeaf can framed by fresh tulsi leaves and #E07A5F Citrus Accent badges. "
                    "Bottom-Right Zone: Mandatory FSSAI license placement and 250ml net weight callout "
                    "on #F4EFE6 background with #1F2933 text."
                ),
                "cta_text": "Shop Now",
            },
            {
                "aspect_ratio": "9:16",
                "headline": "Crisp Low-Sugar Tea Break",
                "visual_layout": (
                    "Top Zone: #F4EFE6 canvas featuring bold #1B4332 headline. Middle Zone: Vertical "
                    "chilled ZestLeaf can against a #E07A5F accent splash. Bottom-Right Zone: Mandatory "
                    "FSSAI license placement and 250ml net weight callout on #F4EFE6 with #1F2933 text."
                ),
                "cta_text": "Order Fast",
            },
            {
                "aspect_ratio": "16:9",
                "headline": "Tulsi-Ginger Iced Tea. Just Rs. 40.",
                "visual_layout": (
                    "Left Zone: #1B4332 split panel with ZestLeaf can and #E07A5F callout badge. "
                    "Right Zone: #F4EFE6 panel with #1F2933 copy. Bottom-Right Zone: Mandatory FSSAI "
                    "license placement and 250ml net weight callout on #F4EFE6 with #1F2933 text."
                ),
                "cta_text": "Buy Instant",
            },
        ],
    },
}

is_embed = st.query_params.get("mode") == "embed"

st.set_page_config(
    page_title="Pod 2 | Brand & Market Intelligence Studio",
    page_icon="🌿",
    layout="wide",
    initial_sidebar_state="collapsed" if is_embed else "expanded",
)

if not is_embed:
    with st.sidebar:
        st.markdown("### Studio Controls")
        demo_mode = st.toggle(
            "Instant Demo Replay (0 API Calls)",
            value=False,
            help="Replays a saved 3-attempt self-healing run in 0.4s without spending Gemini quota.",
        )
        use_ai_image = st.toggle(
            "Generate Custom AI Product Photo (Gemini Image)",
            value=False,
            help="Uses gemini-2.5-flash-image to generate a bespoke product photo (1 extra API call). When off, uses instant keyword-matched product photography.",
        )
        max_revisions = st.slider("Max Self-Correction Attempts", min_value=1, max_value=5, value=5)
        st.divider()
        st.caption("AIxProduct @ VGSoM | Pod 2")
        st.caption("Engine: LangGraph + FAISS + Gemini")
else:
    demo_mode = False
    use_ai_image = False
    max_revisions = 5

if not is_embed:
    render_studio_header()

tab_studio, tab_rules = st.tabs(["Creative & Compliance Studio", "Rulebook Sandbox (Assessor)"])

with tab_studio:
    col_left, col_right = st.columns([1.15, 1])

    with col_left:
        preset_choice = st.selectbox("Load Sample Campaign Brief", list(PRESET_BRIEFS.keys()))
        sku_brief = st.text_area(
            "SKU Campaign Brief",
            value=PRESET_BRIEFS[preset_choice],
            height=130,
            placeholder="Describe the SKU, price point, key benefits, and visual direction...",
        )

    with col_right:
        brand_palette = st.text_input(
            "Approved Brand Color Palette (Hex Codes)",
            value="Primary Forest Green (#1B4332), Warm Sand (#F4EFE6), Citrus Accent (#E07A5F), Charcoal Text (#1F2933)",
        )
        st.caption("Approved Brand Swatches")
        render_palette_swatches(brand_palette)

    run_clicked = st.button("Generate & Audit Creative Pack", type="primary", use_container_width=True)

    if run_clicked:
        if not sku_brief.strip():
            st.warning("Enter an SKU campaign brief before running.")
        elif demo_mode:
            live_box = st.empty()
            demo_steps = [
                ("RULES", [], 0.35),
                ("DRAFTER", [], 0.40),
                ("CRITIC", [], 0.40),
                ("FEEDBACK_YELLOW", [DEMO_REPLAY_STATE["audit_log"][0]], 0.55),
                ("DRAFTER_REVISE", [DEMO_REPLAY_STATE["audit_log"][0]], 0.60),
                ("CRITIC_REAUDIT", DEMO_REPLAY_STATE["audit_log"][:2], 0.50),
                ("PASS", DEMO_REPLAY_STATE["audit_log"], 0.40),
            ]
            for stg, partial_log, wait_s in demo_steps:
                with live_box.container():
                    render_drafter_critic_animation(
                        partial_log,
                        "PASS" if stg == "PASS" else "PENDING",
                        live_stage=stg,
                    )
                time.sleep(wait_s)
            live_box.empty()
            st.session_state["last_result"] = DEMO_REPLAY_STATE
            st.session_state["last_elapsed"] = 3.20
            st.session_state["hero_image_uri"] = None
        else:
            start_t = time.perf_counter()
            live_box = st.empty()
            try:
                graph = build_m1_graph()
                initial_state: BrandStudioState = {
                    "sku_brief": sku_brief.strip(),
                    "brand_palette": brand_palette.strip(),
                    "retrieved_rules": "",
                    "current_draft": None,
                    "audit_log": [],
                    "revision_count": 0,
                    "max_revisions": max_revisions,
                    "status": "PENDING",
                }
                result = initial_state
                prev_log_len = 0
                prev_rev_count = 0

                for state_snap in graph.stream(initial_state, stream_mode="values"):
                    result = state_snap
                    logs = state_snap.get("audit_log", [])
                    rev_count = state_snap.get("revision_count", 0)
                    status_now = state_snap.get("status", "PENDING")

                    if not state_snap.get("retrieved_rules"):
                        with live_box.container():
                            render_drafter_critic_animation(logs, status_now, live_stage="RULES")
                    elif not state_snap.get("current_draft"):
                        with live_box.container():
                            render_drafter_critic_animation(logs, status_now, live_stage="DRAFTER")
                    elif len(logs) > prev_log_len and logs[-1].get("status") == "FAIL":
                        with live_box.container():
                            render_drafter_critic_animation(logs, status_now, live_stage="FEEDBACK_YELLOW")
                        time.sleep(0.55)
                        with live_box.container():
                            render_drafter_critic_animation(logs, status_now, live_stage="DRAFTER_REVISE")
                        time.sleep(0.55)
                    elif rev_count > prev_rev_count and status_now != "PASS":
                        with live_box.container():
                            render_drafter_critic_animation(logs, status_now, live_stage="CRITIC_REAUDIT")
                        time.sleep(0.50)
                    elif status_now == "PASS":
                        if prev_log_len > 0:
                            with live_box.container():
                                render_drafter_critic_animation(logs, "PENDING", live_stage="CRITIC_REAUDIT")
                            time.sleep(0.45)
                        with live_box.container():
                            render_drafter_critic_animation(logs, "PASS", live_stage="PASS")
                        time.sleep(0.35)
                    else:
                        with live_box.container():
                            render_drafter_critic_animation(logs, status_now, live_stage="CRITIC")

                    prev_log_len = len(logs)
                    prev_rev_count = rev_count

                live_box.empty()
                st.session_state["last_result"] = result
                st.session_state["last_elapsed"] = round(time.perf_counter() - start_t, 2)

                if use_ai_image:
                    with st.spinner("Generating custom AI product photography..."):
                        st.session_state["hero_image_uri"] = generate_ai_hero_image(sku_brief.strip())
                else:
                    st.session_state["hero_image_uri"] = None
            except Exception as exc:
                live_box.empty()
                st.error(
                    f"API execution stopped: {exc}\n\n"
                    "Tip: Turn on 'Instant Demo Replay (0 API Calls)' in the left sidebar or switch "
                    "the Gemini model name in src/agents/m1_creative_loop.py if free-tier quota is full."
                )

    if "last_result" in st.session_state:
        res = st.session_state["last_result"]
        elapsed = st.session_state.get("last_elapsed", 0)
        st.divider()

        m1, m2, m3 = st.columns(3)
        m1.metric("Final Compliance Status", res["status"])
        m2.metric("Self-Correction Loops", f"{res['revision_count']} attempt(s)")
        m3.metric("Total Latency", f"{elapsed}s")

        st.subheader("Self-Auditing Trail (Animated Drafter ↔ Critic Loop)")
        render_drafter_critic_animation(res.get("audit_log", []), res.get("status", "PENDING"))

        for entry in res.get("audit_log", []):
            is_pass = entry["status"] == "PASS"
            badge = "PASS" if is_pass else f"FAIL ({', '.join(entry['violated_rule_ids'])})"
            with st.expander(f"Attempt #{entry['attempt']} - {badge}", expanded=True):
                if is_pass:
                    st.success(entry["feedback"])
                else:
                    st.warning(entry["feedback"])

        draft = res.get("current_draft")
        if draft:
            st.subheader("A/B Variant Testing Studio")
            promoted_hook = render_ab_testing_arena(draft, brand_palette, sku_brief)

            st.markdown("**Primary Ad Copy & Mandatory Footnotes**")
            st.write(draft["promo_copy"])

            st.markdown("**Campaign Creative Suite (Brand-Locked Preview)**")
            specs_by_ratio = {s["aspect_ratio"]: dict(s) for s in draft["format_specs"]}
            if promoted_hook:
                for ratio_key in specs_by_ratio:
                    specs_by_ratio[ratio_key]["headline"] = promoted_hook

            hero_uri = st.session_state.get("hero_image_uri")

            row1_left, row1_right = st.columns([1.15, 0.85], gap="large")
            if "1:1" in specs_by_ratio:
                with row1_left:
                    st.caption("Instagram & Quick-Commerce Feed (1:1)")
                    render_ad_mockup(specs_by_ratio["1:1"], brand_palette, sku_brief, hero_image_uri=hero_uri)
                    with st.expander("Art Director Spec (1:1)"):
                        st.caption(specs_by_ratio["1:1"]["visual_layout"])

            if "9:16" in specs_by_ratio:
                with row1_right:
                    st.caption("Stories & Reels Full-Screen Poster (9:16)")
                    render_ad_mockup(specs_by_ratio["9:16"], brand_palette, sku_brief, hero_image_uri=hero_uri)
                    with st.expander("Art Director Spec (9:16)"):
                        st.caption(specs_by_ratio["9:16"]["visual_layout"])

            if "16:9" in specs_by_ratio:
                st.markdown("<div style='height:12px;'></div>", unsafe_allow_html=True)
                st.caption("Web Hero & YouTube Masthead Banner (16:9)")
                render_ad_mockup(specs_by_ratio["16:9"], brand_palette, sku_brief, hero_image_uri=hero_uri)
                with st.expander("Art Director Spec (16:9)"):
                    st.caption(specs_by_ratio["16:9"]["visual_layout"])

            st.download_button(
                label="Download Compliant Creative Pack (JSON)",
                data=json.dumps(draft, indent=2),
                file_name="compliant_creative_pack.json",
                mime="application/json",
            )

with tab_rules:
    render_rulebook_editor(RULES_FILE)