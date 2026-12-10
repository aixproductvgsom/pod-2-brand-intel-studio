import html as html_lib
import json
import os
import sys
import time
from pathlib import Path

import streamlit as st

try:
    from src.agents.m0_market_intel import (
        format_brief_with_intel,
        render_market_intel_card,
        run_market_intel,
    )
except Exception:
    format_brief_with_intel = lambda brief, _intel=None: brief  # noqa: E731
    render_market_intel_card = lambda _intel=None: None  # noqa: E731
    run_market_intel = lambda *args, **kwargs: None  # noqa: E731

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
from src.agents.m2_pop_pod import generate_pop_pod_analysis
from src.ui.background import render_page_background, trigger_boot_replay
from src.ui.ab_arena import render_ab_testing_arena
from src.ui.header import render_studio_header
import src.ui.mockups as mockups_ui
from src.ui.mockups import render_ad_mockup, render_palette_swatches
from src.ui.pop_pod_arena import render_pop_pod_section
from src.ui.powerbi_brief_panel import render_powerbi_brief_builder
from src.ui.sfa_arena import render_sfa_and_learning_section
from src.ui.presets import CATEGORY_PRESETS
from src.ui.rulebook_editor import render_rulebook_editor
from src.ui.telemetry import render_drafter_critic_animation, render_generating_button_loader

RULES_FILE = PROJECT_ROOT / "data" / "brand_guidelines" / "fmcg_claims_rules.md"


def _shoot_hero_visuals(brief_text: str, palette_text: str, custom_dir: str = "", multi_angle: bool = False):
    if hasattr(mockups_ui, "generate_ai_hero_suite"):
        return mockups_ui.generate_ai_hero_suite(
            brief_text,
            palette_text,
            custom_direction=custom_dir,
            multi_angle=multi_angle,
        )
    uri = mockups_ui.generate_ai_hero_image(brief_text)
    return {"1:1": uri, "9:16": uri, "16:9": uri} if uri else None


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
            help="Replays saved runs without spending Gemini quota.",
        )
        use_ai_image = st.toggle(
            "Generate Custom AI Product Photo (Gemini Image)",
            value=True,
            help="Generates bespoke studio product photos matched to your exact SKU and hex palette.",
        )
        multi_angle_ai = st.toggle(
            "Multi-Angle AI Shoot (Separate 1:1, 9:16 & 16:9 Photos)",
            value=False,
            help="Generates 3 distinct camera angles (uses 3 image calls instead of 1).",
        )
        max_revisions = st.slider("Max Self-Correction Attempts", min_value=1, max_value=5, value=5)
        st.divider()
        if st.button("Replay Robotic Intro", use_container_width=True):
            trigger_boot_replay()
            st.rerun()
        st.divider()
        st.caption("AIxProduct @ VGSoM | Pod 2")
        st.caption("Engine: LangGraph + FAISS + Gemini")
else:
    demo_mode = False
    use_ai_image = True
    multi_angle_ai = False
    max_revisions = 5

just_booted = render_page_background(enable_boot=not is_embed)

if not is_embed:
    render_studio_header(delay_s=3.45 if just_booted else 0.10)


def _on_category_change() -> None:
    chosen = st.session_state["category_preset_select"]
    preset = CATEGORY_PRESETS[chosen]
    st.session_state["sku_brief_box"] = preset["brief"]
    st.session_state["brand_palette_box"] = preset["palette"]
    st.session_state["market_leader_box"] = preset["market_leader"]
    st.session_state["pop_pod_leader_input"] = preset["market_leader"]


first_category = next(iter(CATEGORY_PRESETS))
if "sku_brief_box" not in st.session_state:
    st.session_state["sku_brief_box"] = CATEGORY_PRESETS[first_category]["brief"]
if "brand_palette_box" not in st.session_state:
    st.session_state["brand_palette_box"] = CATEGORY_PRESETS[first_category]["palette"]
if "market_leader_box" not in st.session_state:
    st.session_state["market_leader_box"] = CATEGORY_PRESETS[first_category]["market_leader"]

NAV_OPTIONS = ["Creative & Compliance Studio", "Rulebook Sandbox (Assessor)"]
if hasattr(st, "segmented_control"):
    active_view = st.segmented_control(
        "Studio Workspace",
        NAV_OPTIONS,
        default=NAV_OPTIONS[0],
        label_visibility="collapsed",
        key="studio_nav_view",
    ) or NAV_OPTIONS[0]
else:
    active_view = st.radio(
        "Studio Workspace",
        NAV_OPTIONS,
        horizontal=True,
        label_visibility="collapsed",
        key="studio_nav_view",
    )

st.markdown("<div style='height:6px;'></div>", unsafe_allow_html=True)

if active_view == "Rulebook Sandbox (Assessor)":
    render_rulebook_editor(RULES_FILE)
else:
    render_powerbi_brief_builder(
        st.session_state.get("category_preset_select", first_category),
        demo_mode=demo_mode,
    )

    with st.container(border=True):
        col_left, col_right = st.columns([1.15, 1], gap="large")

        with col_left:
            preset_choice = st.selectbox(
                "Select Product Category Preset",
                list(CATEGORY_PRESETS.keys()),
                key="category_preset_select",
                on_change=_on_category_change,
            )
            target_city = st.selectbox(
                "Target Launch City (Live Shelf & Demand Intel)",
                ["Bengaluru", "Mumbai", "Delhi NCR", "Hyderabad", "Chennai"],
                key="target_city_select",
            )
            sku_brief = st.text_area(
                "SKU Campaign Brief",
                key="sku_brief_box",
                height=135,
                placeholder="Describe the SKU, price point, key benefits, and visual direction...",
            )

        with col_right:
            brand_palette = st.text_input(
                "Approved Brand Color Palette (Hex Codes)",
                key="brand_palette_box",
            )
            st.caption("Approved Brand Swatches")
            render_palette_swatches(brand_palette)
            st.markdown("<div style='height:6px;'></div>", unsafe_allow_html=True)
            market_leader = st.text_input(
                "Market Standard Benchmark (for POP / POD Analysis)",
                key="market_leader_box",
                placeholder="e.g., Coca-Cola & Pepsi, Lay's India, Amul...",
            )

    run_clicked = st.button(
        "Generate & Audit Creative Pack",
        type="primary",
        use_container_width=True,
        key="btn_main_generate",
    )
    loader_slot = st.empty()
    live_box = st.empty()

    if run_clicked:
        if not sku_brief.strip():
            st.warning("Enter an SKU campaign brief before running.")
        else:
            st.session_state.pop("last_result", None)
            st.session_state.pop("pop_pod_result", None)
            st.session_state.pop("sfa_plan_result", None)
            st.session_state.pop("last_market_intel", None)

            enriched_brief = sku_brief.strip()
            try:
                intel_data = run_market_intel(
                    category=preset_choice,
                    sku_brief=sku_brief.strip(),
                    market_leader=market_leader.strip(),
                    city=target_city,
                    demo_mode=demo_mode,
                )
                st.session_state["last_market_intel"] = intel_data
                enriched_brief = format_brief_with_intel(sku_brief.strip(), intel_data)
            except Exception as intel_exc:
                st.session_state["last_market_intel"] = None
                st.caption(f"Live market intel skipped ({intel_exc}); continuing with standard brief.")

            if demo_mode:
                with loader_slot.container():
                    render_generating_button_loader()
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
                loader_slot.empty()
                live_box.empty()
                st.session_state["last_result"] = DEMO_REPLAY_STATE
                st.session_state["last_elapsed"] = 3.20
                st.session_state["hero_image_uri"] = None
                if market_leader.strip():
                    st.session_state["pop_pod_leader_input"] = market_leader.strip()
                    st.session_state["pop_pod_result"] = generate_pop_pod_analysis(
                        enriched_brief,
                        market_leader.strip(),
                        demo_mode=True,
                    )
            else:
                with loader_slot.container():
                    render_generating_button_loader()
                start_t = time.perf_counter()
                try:
                    graph = build_m1_graph()
                    initial_state: BrandStudioState = {
                        "sku_brief": enriched_brief,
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

                    loader_slot.empty()
                    live_box.empty()
                    st.session_state["last_result"] = result
                    st.session_state["last_elapsed"] = round(time.perf_counter() - start_t, 2)

                    if use_ai_image:
                        with st.spinner("Shooting custom AI product photography for your SKU..."):
                            st.session_state["hero_image_uri"] = _shoot_hero_visuals(
                                enriched_brief,
                                brand_palette.strip(),
                                multi_angle=multi_angle_ai,
                            )
                    else:
                        st.session_state["hero_image_uri"] = None

                    if market_leader.strip():
                        with st.spinner(f"Running POP & POD benchmark against {market_leader.strip()}..."):
                            st.session_state["pop_pod_leader_input"] = market_leader.strip()
                            st.session_state["pop_pod_result"] = generate_pop_pod_analysis(
                                enriched_brief,
                                market_leader.strip(),
                                demo_mode=False,
                            )
                except Exception as exc:
                    loader_slot.empty()
                    live_box.empty()
                    st.error(
                        f"API execution stopped: {exc}\n\n"
                        "Tip: Turn on 'Instant Demo Replay (0 API Calls)' in the left sidebar."
                    )

    if "last_result" in st.session_state:
        res = st.session_state["last_result"]
        elapsed = st.session_state.get("last_elapsed", 0)
        st.divider()

        try:
            render_market_intel_card(st.session_state.get("last_market_intel"))
        except Exception:
            pass

        m1, m2, m3 = st.columns(3)
        m1.metric("Final Compliance Status", str(res.get("status", "PENDING")))
        m2.metric("Self-Correction Loops", f"{res.get('revision_count', 0)} attempt(s)")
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

            safe_copy = html_lib.escape(draft["promo_copy"])
            st.markdown(
                f"<div style='background:rgba(18,26,36,0.92);border:1px solid rgba(189,159,103,0.32);"
                f"border-left:4px solid #BD9F67;border-radius:12px;padding:16px 20px;margin:14px 0 22px 0;'>"
                f"<div style='font-family:\"Orbitron\",sans-serif;font-size:11.5px;font-weight:700;"
                f"color:#BD9F67;letter-spacing:1px;margin-bottom:6px;'>PRIMARY AD COPY &amp; MANDATORY FOOTNOTES</div>"
                f"<div style='color:#F1F5F9;font-size:14px;line-height:1.6;'>{safe_copy}</div>"
                f"</div>",
                unsafe_allow_html=True,
            )

            st.markdown("**Campaign Creative Suite (Brand-Locked Preview)**")

            with st.expander("Customize Product Photography (AI Art Direction or Upload Pack Photo)", expanded=False):
                vc1, vc2 = st.columns([2.2, 1])
                with vc1:
                    custom_art_dir = st.text_input(
                        "Custom Studio Art Direction",
                        placeholder="e.g., Matte terracotta pouch surrounded by popped makhana, red chillies, moody rim light",
                        key="custom_photo_prompt",
                    )
                with vc2:
                    st.markdown("<div style='height:28px;'></div>", unsafe_allow_html=True)
                    if st.button("Re-Shoot AI Photo", use_container_width=True):
                        with st.spinner("Rendering bespoke AI product photography..."):
                            suites = _shoot_hero_visuals(
                                enriched_brief if "enriched_brief" in locals() else sku_brief.strip(),
                                brand_palette.strip(),
                                custom_dir=custom_art_dir,
                                multi_angle=multi_angle_ai,
                            )
                            if suites:
                                st.session_state["hero_image_uri"] = suites
                            else:
                                st.warning("Gemini Image endpoint unavailable on current key/quota; showing SKU-matched preset angles.")

                uploaded_pack = st.file_uploader(
                    "Or upload your own SKU product photo (PNG / JPG)",
                    type=["png", "jpg", "jpeg", "webp"],
                    key="custom_pack_upload",
                )
                if uploaded_pack is not None:
                    import base64 as _b64
                    b64_str = _b64.b64encode(uploaded_pack.getvalue()).decode("utf-8")
                    data_uri = f"data:{uploaded_pack.type};base64,{b64_str}"
                    st.session_state["hero_image_uri"] = {"1:1": data_uri, "9:16": data_uri, "16:9": data_uri}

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

        # Renders POP & POD comparison right below the generated ad pack
        render_pop_pod_section(market_leader, sku_brief, demo_mode=demo_mode)
        render_sfa_and_learning_section(
            category_name=st.session_state.get("category_preset_select", first_category),
            current_brief=sku_brief,
            market_leader=market_leader,
            draft=locals().get("draft"),
            demo_mode=demo_mode,
        )