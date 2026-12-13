import base64
import html as html_lib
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
from src.agents.m2_pop_pod import generate_pop_pod_analysis
from src.ui.ab_arena import render_ab_testing_arena
from src.ui.background import render_page_background, trigger_boot_replay
from src.ui.header import render_studio_header
import src.ui.mockups as mockups_ui
from src.ui.pop_pod_arena import render_pop_pod_section
from src.ui.presets import CATEGORY_PRESETS
from src.ui.rulebook_editor import render_rulebook_editor
from src.ui.telemetry import render_drafter_critic_animation, render_generating_button_loader
from src.utils.campaign_memory import load_memories

try:
    from src.ui.powerbi_brief_panel import render_powerbi_brief_builder
except Exception:
    render_powerbi_brief_builder = None

try:
    from src.ui.sfa_arena import render_sfa_and_learning_section
except Exception:
    render_sfa_and_learning_section = None

RULES_FILE = PROJECT_ROOT / "data" / "brand_guidelines" / "fmcg_claims_rules.md"


def _format_latency(seconds_val: float) -> tuple[str, str]:
    """Formats latency cleanly so multi-loop free-tier runs read gracefully."""
    s = float(seconds_val or 0.0)
    if s >= 60.0:
        mins = int(s // 60)
        rem = int(round(s % 60))
        return f"{mins}m {rem:02d}s", "Multi-agent RAG + BI pass"
    return f"{s:.2f}s", "Real-time neural pass"


def _render_hud_section_title(stage_tag: str, title: str, subtitle: str = "") -> None:
    """Renders distinct major stage headers with a gold spine, cyan stage badge, and muted subtitle."""
    sub_html = (
        f"<div style='font-family:\"Plus Jakarta Sans\",sans-serif;color:#94A3B8;"
        f"font-size:12.5px;margin-top:4px;line-height:1.45;'>{html_lib.escape(subtitle)}</div>"
        if subtitle
        else ""
    )
    st.markdown(
        f"<div style='margin:24px 0 14px 0;padding:12px 16px;"
        f"background:linear-gradient(90deg, rgba(189,159,103,0.11) 0%, rgba(13,20,30,0.45) 55%, transparent 100%);"
        f"border-left:4px solid #BD9F67;border-bottom:1px solid rgba(189,159,103,0.22);border-radius:0 10px 10px 0;'>"
        f"<div style='display:inline-block;background:rgba(0,245,212,0.12);border:1px solid rgba(0,245,212,0.38);"
        f"color:#00F5D4;font-family:\"JetBrains Mono\",monospace;font-size:10px;font-weight:700;"
        f"letter-spacing:1.4px;padding:2px 9px;border-radius:999px;margin-bottom:6px;'>"
        f"{html_lib.escape(stage_tag)}</div>"
        f"<div style='font-family:\"Orbitron\",sans-serif;font-size:18.5px;font-weight:700;"
        f"color:#F8FAFC;letter-spacing:0.6px;'>{html_lib.escape(title)}</div>"
        f"{sub_html}</div>",
        unsafe_allow_html=True,
    )


def _render_cognitive_pipeline_ribbon(slot=None, running_stage: int | None = None) -> None:
    """Renders and live-updates the 5-stage Cognitive Enterprise status strip."""
    target = slot if slot is not None else st

    has_bi = "pbi_last_trace" in st.session_state
    has_res = "last_result" in st.session_state
    res_passed = has_res and st.session_state["last_result"].get("status") == "PASS"
    has_pop = "pop_pod_result" in st.session_state
    has_sfa = ("sfa_plan_result" in st.session_state) or st.session_state.get("outcome_saved_this_run", False)
    mem_count = len(load_memories())

    stages = [
        (1, "01 // OBSERVE", "Power BI & Shelf KPIs", has_bi or has_res),
        (2, "02 // AUDIT", "FAISS RAG & Critic Gate", res_passed),
        (3, "03 // PREDICT", "A/B CTR & Ad Suite", has_res or bool(st.session_state.get("hero_image_uri"))),
        (4, "04 // POSITION", "POP / POD Benchmark", has_pop),
        (5, "05 // ACT & LEARN", f"Field SFA & Memory ({mem_count})" if mem_count else "Field SFA & Memory", has_sfa),
    ]

    cards_html = []
    for idx, code, desc, done in stages:
        is_running = running_stage == idx
        if is_running:
            bd = "rgba(250, 204, 21, 0.85)"
            bg = "linear-gradient(145deg, rgba(250,204,21,0.16), rgba(13,20,30,0.96))"
            dot = "#FDE047"
            status_lbl = "RUNNING"
        elif done:
            bd = "rgba(16, 185, 129, 0.75)"
            bg = "linear-gradient(145deg, rgba(16,185,129,0.15), rgba(13,20,30,0.96))"
            dot = "#34D399"
            status_lbl = "ACTIVE"
        else:
            bd = "rgba(189, 159, 103, 0.24)"
            bg = "linear-gradient(145deg, rgba(17,25,36,0.92), rgba(11,16,24,0.92))"
            dot = "#64748B"
            status_lbl = "READY"

        cards_html.append(
            f"<div style='flex:1;min-width:160px;background:{bg};border:1px solid {bd};"
            f"border-radius:12px;padding:12px 16px;box-shadow:0 6px 18px rgba(0,0,0,0.28);transition:all 0.25s ease;'>"
            f"<div style='display:flex;justify-content:space-between;align-items:center;margin-bottom:5px;'>"
            f"<span style='font-family:\"JetBrains Mono\",monospace;font-size:10.5px;font-weight:700;color:#BD9F67;letter-spacing:0.9px;'>{code}</span>"
            f"<span style='font-family:\"JetBrains Mono\",monospace;font-size:9.5px;font-weight:700;color:{dot};letter-spacing:0.5px;'>&bull; {status_lbl}</span>"
            f"</div>"
            f"<div style='font-family:\"Space Grotesk\",\"Inter\",sans-serif;font-size:13px;font-weight:600;color:#F1F5F9;letter-spacing:0.1px;'>{desc}</div>"
            f"</div>"
        )

    target.markdown(
        f"<div style='display:flex;gap:12px;flex-wrap:wrap;margin:10px 0 20px 0;'>{''.join(cards_html)}</div>",
        unsafe_allow_html=True,
    )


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


def _run_creative_loop_stage(
    brief_clean: str,
    palette_clean: str,
    max_rev: int,
    is_demo: bool,
    ribbon_slot,
    loader_slot,
    live_box,
) -> bool:
    """Executes Stage 02/03 creative drafting & compliance audit. Returns True on success."""
    _render_cognitive_pipeline_ribbon(slot=ribbon_slot, running_stage=2)

    if is_demo:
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
        _render_cognitive_pipeline_ribbon(slot=ribbon_slot)
        return True

    with loader_slot.container():
        render_generating_button_loader()
    start_t = time.perf_counter()
    try:
        graph = build_m1_graph()
        initial_state: BrandStudioState = {
            "sku_brief": brief_clean,
            "brand_palette": palette_clean,
            "retrieved_rules": "",
            "current_draft": None,
            "audit_log": [],
            "revision_count": 0,
            "max_revisions": max_rev,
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
        _render_cognitive_pipeline_ribbon(slot=ribbon_slot)
        return True
    except Exception as exc:
        loader_slot.empty()
        live_box.empty()
        _render_cognitive_pipeline_ribbon(slot=ribbon_slot)
        st.error(
            f"API execution stopped: {exc}\n\n"
            "Tip: Turn on 'Instant Demo Replay (0 API Calls)' in the left sidebar."
        )
        return False


def _run_ai_photo_stage(
    brief_clean: str,
    palette_clean: str,
    use_ai: bool,
    multi_angle: bool,
    is_demo: bool,
    ribbon_slot,
) -> None:
    """Executes AI Product Photography independently."""
    _render_cognitive_pipeline_ribbon(slot=ribbon_slot, running_stage=3)
    if is_demo or not use_ai:
        st.session_state["hero_image_uri"] = None
        if is_demo:
            st.info("Demo mode active — using preset studio product mockups.")
        else:
            st.info("Custom AI Product Photo toggle is off — using preset studio mockups.")
        _render_cognitive_pipeline_ribbon(slot=ribbon_slot)
        return

    with st.spinner("Shooting custom AI product photography for your SKU..."):
        suites = _shoot_hero_visuals(
            brief_clean,
            palette_clean,
            multi_angle=multi_angle,
        )
        st.session_state["hero_image_uri"] = suites
        if suites:
            st.session_state.pop("custom_uploaded_uri", None)
        else:
            st.warning("Gemini Image endpoint unavailable/busy on current key; showing SKU-matched preset angles.")
    _render_cognitive_pipeline_ribbon(slot=ribbon_slot)


def _run_pop_pod_stage(
    brief_clean: str,
    leader_clean: str,
    is_demo: bool,
    ribbon_slot,
) -> None:
    """Executes Stage 04 POP / POD benchmark independently."""
    if not leader_clean:
        st.warning("Enter a Market Standard Benchmark before running POP / POD.")
        return
    _render_cognitive_pipeline_ribbon(slot=ribbon_slot, running_stage=4)
    with st.spinner(f"Running POP & POD benchmark against {leader_clean}..."):
        st.session_state["pop_pod_leader_input"] = leader_clean
        st.session_state["pop_pod_result"] = generate_pop_pod_analysis(
            brief_clean,
            leader_clean,
            demo_mode=is_demo,
        )
    _render_cognitive_pipeline_ribbon(slot=ribbon_slot)


def _run_sfa_stage(
    brief_clean: str,
    leader_clean: str,
    is_demo: bool,
    ribbon_slot,
) -> None:
    """Executes Stage 05 Field SFA replenishment plan independently."""
    _render_cognitive_pipeline_ribbon(slot=ribbon_slot, running_stage=5)
    try:
        from src.agents.m3_sfa_replenishment import generate_sfa_action_plan

        with st.spinner("Computing Field SFA outlet replenishment plan..."):
            st.session_state["sfa_plan_result"] = generate_sfa_action_plan(
                sku_brief=brief_clean,
                market_leader=leader_clean,
                pop_pod_data=st.session_state.get("pop_pod_result"),
                territory=st.session_state.get(
                    "sfa_territory_select",
                    "Guwahati Urban & Quick-Commerce Cluster",
                ),
                demo_mode=is_demo,
            )
    except Exception as exc:
        st.warning(f"Field SFA plan unavailable: {exc}")
    _render_cognitive_pipeline_ribbon(slot=ribbon_slot)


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
        "hook_variant_a": "Power through your 3 PM afternoon slump with low-sugar ZestLeaf Tulsi-Ginger Iced Tea at Rs. 40.",
        "hook_variant_b": "Upgrade your afternoon desk ritual: sip crisp brewed Tulsi and zesty Ginger refreshment.",
        "promo_copy": (
            "Refresh your afternoon with new ZestLeaf Tulsi-Ginger Sparkling Iced Tea (250ml Can) at Rs. 40. "
            "Crafted with real brewed tulsi and zesty ginger notes for crisp, low-sugar refreshment. "
            "Order chilled on quick-commerce today. *Contains naturally occurring sugars. Check pack "
            "labels for nutritional panel."
        ),
        "format_specs": [
            {
                "aspect_ratio": "1:1",
                "headline": "Beat the 3 PM Slump for Rs. 40",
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
                "headline": "Mindful 3 PM Refreshment at Rs. 40",
                "visual_layout": (
                    "Top Zone: #F4EFE6 canvas featuring bold #1B4332 headline. Middle Zone: Vertical "
                    "chilled ZestLeaf can against a #E07A5F accent splash. Bottom-Right Zone: Mandatory "
                    "FSSAI license placement and 250ml net weight callout on #F4EFE6 with #1F2933 text."
                ),
                "cta_text": "Try ZestLeaf",
            },
            {
                "aspect_ratio": "16:9",
                "headline": "Break Your Soda Routine for Rs. 40",
                "visual_layout": (
                    "Left Zone: #1B4332 split panel with ZestLeaf can and #E07A5F callout badge. "
                    "Right Zone: #F4EFE6 panel with #1F2933 copy. Bottom-Right Zone: Mandatory FSSAI "
                    "license placement and 250ml net weight callout on #F4EFE6 with #1F2933 text."
                ),
                "cta_text": "Order Fresh Pack",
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

render_page_background(enable_boot=not is_embed)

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
            help="Generates a bespoke studio product photo matched to your exact SKU and hex palette.",
        )
        multi_angle_ai = st.toggle(
            "Multi-Angle AI Shoot (Separate 1:1, 9:16 & 16:9 Photos)",
            value=False,
            help="Generates 3 distinct camera angles (uses 3 image calls instead of 1).",
        )
        max_revisions = st.slider("Max Self-Correction Attempts", min_value=1, max_value=5, value=5)
        st.divider()
        if st.button("⟲ Replay Robotic Intro", use_container_width=True):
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

if not is_embed:
    render_studio_header()


def _on_category_change() -> None:
    chosen = st.session_state["category_preset_select"]
    preset = CATEGORY_PRESETS[chosen]
    st.session_state["pbi_category_picker"] = chosen
    st.session_state["sku_brief_box"] = preset["brief"]
    st.session_state["brand_palette_box"] = preset["palette"]
    st.session_state["market_leader_box"] = preset["market_leader"]
    st.session_state["pop_pod_leader_input"] = preset["market_leader"]
    st.session_state.pop("pbi_last_trace", None)
    st.session_state.pop("custom_uploaded_uri", None)


first_category = next(iter(CATEGORY_PRESETS))
if "sku_brief_box" not in st.session_state:
    st.session_state["sku_brief_box"] = CATEGORY_PRESETS[first_category]["brief"]
if "brand_palette_box" not in st.session_state:
    st.session_state["brand_palette_box"] = CATEGORY_PRESETS[first_category]["palette"]
if "market_leader_box" not in st.session_state:
    st.session_state["market_leader_box"] = CATEGORY_PRESETS[first_category]["market_leader"]

# Top Workspace Switcher + 5-Stage Cognitive Enterprise Pipeline Ribbon
NAV_OPTIONS = ["Creative & Compliance Studio", "Rulebook Sandbox (Assessor)"]
nav_col, _ = st.columns([1.2, 1])
with nav_col:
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

ribbon_slot = st.empty()
_render_cognitive_pipeline_ribbon(slot=ribbon_slot)

if active_view == "Rulebook Sandbox (Assessor)":
    render_rulebook_editor(RULES_FILE)
else:
    if render_powerbi_brief_builder is not None:
        render_powerbi_brief_builder(
            st.session_state.get("category_preset_select", first_category),
            demo_mode=demo_mode,
            on_stage_change=lambda stg: _render_cognitive_pipeline_ribbon(
                slot=ribbon_slot, running_stage=stg
            ),
        )

    with st.container(border=True):
        col_left, col_right = st.columns([1.15, 1], gap="large")

        with col_left:
            st.selectbox(
                "Select Product Category Preset",
                list(CATEGORY_PRESETS.keys()),
                key="category_preset_select",
                on_change=_on_category_change,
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
            mockups_ui.render_palette_swatches(brand_palette)
            st.markdown("<div style='height:6px;'></div>", unsafe_allow_html=True)
            market_leader = st.text_input(
                "Market Standard Benchmark (for POP / POD Analysis)",
                key="market_leader_box",
                placeholder="e.g., Coca-Cola & Pepsi, Lay's India, Amul...",
            )

    # Individual Start Buttons per Module + Full Sequence Option
    st.markdown("**Individual Module Start Controls** · *Click any module button to run it on its own*")
    b1, b2, b3, b4, b5 = st.columns([1.25, 1.15, 1.1, 1.1, 1.1], gap="small")
    with b1:
        btn_creative = st.button(
            "1. Start Creative Audit",
            type="primary",
            use_container_width=True,
            key="btn_start_creative",
        )
    with b2:
        btn_photo = st.button(
            "2. Start AI Photo Shoot",
            use_container_width=True,
            key="btn_start_photo",
        )
    with b3:
        btn_pop_pod = st.button(
            "3. Start POP / POD",
            use_container_width=True,
            key="btn_start_pop_pod",
        )
    with b4:
        btn_sfa = st.button(
            "4. Start Field SFA",
            use_container_width=True,
            key="btn_start_sfa",
        )
    with b5:
        btn_run_all = st.button(
            "Run All Stages",
            use_container_width=True,
            key="btn_start_all",
        )

    loader_slot = st.empty()
    live_box = st.empty()

    brief_clean = sku_brief.strip()
    palette_clean = brand_palette.strip()
    leader_clean = market_leader.strip()

    if btn_creative:
        if not brief_clean:
            st.warning("Enter an SKU campaign brief before running.")
        else:
            st.session_state.pop("last_result", None)
            st.session_state.pop("custom_uploaded_uri", None)
            st.session_state.pop("outcome_saved_this_run", None)
            ok = _run_creative_loop_stage(
                brief_clean,
                palette_clean,
                max_revisions,
                demo_mode,
                ribbon_slot,
                loader_slot,
                live_box,
            )
            if ok:
                st.rerun()

    if btn_photo:
        if not brief_clean:
            st.warning("Enter an SKU campaign brief before running.")
        else:
            _run_ai_photo_stage(
                brief_clean,
                palette_clean,
                use_ai_image,
                multi_angle_ai,
                demo_mode,
                ribbon_slot,
            )
            st.rerun()

    if btn_pop_pod:
        if not brief_clean:
            st.warning("Enter an SKU campaign brief before running.")
        else:
            _run_pop_pod_stage(brief_clean, leader_clean, demo_mode, ribbon_slot)
            st.rerun()

    if btn_sfa:
        if not brief_clean:
            st.warning("Enter an SKU campaign brief before running.")
        else:
            _run_sfa_stage(brief_clean, leader_clean, demo_mode, ribbon_slot)
            st.rerun()

    if btn_run_all:
        if not brief_clean:
            st.warning("Enter an SKU campaign brief before running.")
        else:
            st.session_state.pop("last_result", None)
            st.session_state.pop("pop_pod_result", None)
            st.session_state.pop("sfa_plan_result", None)
            st.session_state.pop("custom_uploaded_uri", None)
            st.session_state.pop("outcome_saved_this_run", None)

            ok = _run_creative_loop_stage(
                brief_clean,
                palette_clean,
                max_revisions,
                demo_mode,
                ribbon_slot,
                loader_slot,
                live_box,
            )
            if ok:
                _run_ai_photo_stage(
                    brief_clean,
                    palette_clean,
                    use_ai_image,
                    multi_angle_ai,
                    demo_mode,
                    ribbon_slot,
                )
                if leader_clean:
                    _run_pop_pod_stage(brief_clean, leader_clean, demo_mode, ribbon_slot)
                _run_sfa_stage(brief_clean, leader_clean, demo_mode, ribbon_slot)
                st.rerun()

    # Standalone AI Photo preview if shot before running Creative Audit
    if "last_result" not in st.session_state and st.session_state.get("hero_image_uri"):
        _render_hud_section_title(
            "STAGE 03B // AI PRODUCT PHOTOGRAPHY PREVIEW",
            "Generated SKU Studio Shots",
            "Ready to composite into your ad suite once you run 1. Start Creative Audit.",
        )
        preview_map = st.session_state["hero_image_uri"]
        p_cols = st.columns(3, gap="medium")
        for col, ratio in zip(p_cols, ("1:1", "9:16", "16:9")):
            uri = preview_map.get(ratio) if isinstance(preview_map, dict) else preview_map
            with col:
                st.caption(f"Angle ({ratio})")
                if uri:
                    st.image(uri, use_container_width=True)

    # Post-Run Command Center (With Instant Result Sub-Navigation)
    if "last_result" in st.session_state:
        res = st.session_state["last_result"]
        elapsed = st.session_state.get("last_elapsed", 0)
        draft = res.get("current_draft")
        lat_str, lat_note = _format_latency(elapsed)

        st.divider()
        m1, m2, m3 = st.columns(3)
        m1.metric(
            "Final Compliance Status",
            res["status"],
            delta="100% FSSAI & ASCI Verified" if res["status"] == "PASS" else "Action Required",
        )
        m2.metric(
            "Self-Correction Loops",
            f"{res['revision_count']} attempt(s)",
            delta="Autonomous RAG Healing" if res["revision_count"] > 1 else "First-Pass Clean",
        )
        m3.metric("Total Pipeline Time", lat_str, delta=lat_note, delta_color="off")

        st.markdown("<div style='height:8px;'></div>", unsafe_allow_html=True)

        RESULT_VIEWS = [
            "All Sections (Full Scroll)",
            "01 · Compliance Audit Trail",
            "02 · A/B Arena & Ad Mockups",
            "03 · POP / POD Benchmark",
            "04 · Field SFA & Memory",
        ]
        if hasattr(st, "segmented_control"):
            result_section = st.segmented_control(
                "Jump to Output Stage",
                RESULT_VIEWS,
                default=RESULT_VIEWS[0],
                label_visibility="collapsed",
                key="result_stage_switcher",
            ) or RESULT_VIEWS[0]
        else:
            result_section = st.radio(
                "Jump to Output Stage",
                RESULT_VIEWS,
                horizontal=True,
                label_visibility="collapsed",
                key="result_stage_switcher",
            )

        show_all = result_section == "All Sections (Full Scroll)"

        # SECTION 1: COMPLIANCE TELEMETRY & AUDIT LOGS
        if show_all or result_section.startswith("01"):
            _render_hud_section_title(
                "STAGE 02 // REGULATORY GOVERNANCE",
                "Self-Auditing Trail (Drafter ↔ Critic RAG Loop)",
                "Autonomous verification against FSSAI claims, ASCI comparative rules, and brand hex guardrails.",
            )
            render_drafter_critic_animation(res.get("audit_log", []), res.get("status", "PENDING"))

            for entry in res.get("audit_log", []):
                is_pass = entry["status"] == "PASS"
                badge = "PASS" if is_pass else f"FAIL ({', '.join(entry['violated_rule_ids'])})"
                with st.expander(f"Attempt #{entry['attempt']} — {badge}", expanded=not is_pass or len(res.get("audit_log", [])) == 1):
                    if is_pass:
                        st.success(entry["feedback"])
                    else:
                        st.warning(entry["feedback"])

        # SECTION 2: A/B VARIANT STUDIO & MULTI-FORMAT VISUAL MOCKUPS
        if draft and (show_all or result_section.startswith("02")):
            _render_hud_section_title(
                "STAGE 03 // CREATIVE & CONVERSION PREDICTION",
                "A/B Hook Split-Testing Studio",
                "Pre-flight CTR, 3-second scroll-stop hold, and Kotler value-lever comparison.",
            )
            promoted_hook = render_ab_testing_arena(draft, brand_palette, sku_brief)

            safe_copy = html_lib.escape(draft["promo_copy"])
            st.markdown(
                f"<div style='background:rgba(18,26,36,0.94);border:1px solid rgba(189,159,103,0.34);"
                f"border-left:4px solid #BD9F67;border-radius:12px;padding:16px 20px;margin:14px 0 22px 0;'>"
                f"<div style='font-family:\"Orbitron\",sans-serif;font-size:11px;font-weight:700;"
                f"color:#BD9F67;letter-spacing:1px;margin-bottom:6px;'>PRIMARY AD COPY &amp; MANDATORY FOOTNOTES</div>"
                f"<div style='color:#F1F5F9;font-size:14px;line-height:1.6;'>{safe_copy}</div>"
                f"</div>",
                unsafe_allow_html=True,
            )

            _render_hud_section_title(
                "STAGE 03B // OMNI-CHANNEL VISUAL EXECUTION",
                "Brand-Locked Creative Suite (1:1 · 9:16 · 16:9)",
                "Bespoke product photography composited with approved brand hex tokens and statutory FSSAI zones.",
            )

            with st.expander("Customize Product Photography (AI Art Direction or Upload Pack Photo)", expanded=False):
                vc1, vc2 = st.columns([2.2, 1])
                with vc1:
                    custom_art_dir = st.text_input(
                        "Custom Studio Art Direction",
                        placeholder="e.g., Chilled slim aluminum can surrounded by fresh tulsi leaves, ginger slices, moody rim light",
                        key="custom_photo_prompt",
                    )
                with vc2:
                    st.markdown("<div style='height:28px;'></div>", unsafe_allow_html=True)
                    if st.button("Re-Shoot AI Photo", use_container_width=True):
                        with st.spinner("Rendering bespoke AI product photography..."):
                            suites = _shoot_hero_visuals(
                                sku_brief.strip(),
                                brand_palette.strip(),
                                custom_dir=custom_art_dir,
                                multi_angle=multi_angle_ai,
                            )
                            if suites:
                                st.session_state.pop("custom_uploaded_uri", None)
                                st.session_state["hero_image_uri"] = suites
                            else:
                                st.warning("Gemini Image endpoint busy on current key; showing SKU-matched preset angles.")

                up_col1, up_col2 = st.columns([3, 1])
                with up_col1:
                    uploaded_pack = st.file_uploader(
                        "Or upload your own SKU product photo (PNG / JPG — overrides AI/preset photo immediately)",
                        type=["png", "jpg", "jpeg", "webp"],
                        key="custom_pack_upload",
                    )
                with up_col2:
                    st.markdown("<div style='height:28px;'></div>", unsafe_allow_html=True)
                    if st.button("Clear Uploaded Photo", use_container_width=True):
                        st.session_state.pop("custom_uploaded_uri", None)

                if uploaded_pack is not None:
                    b64_str = base64.b64encode(uploaded_pack.getvalue()).decode("utf-8")
                    data_uri = f"data:{uploaded_pack.type};base64,{b64_str}"
                    st.session_state["custom_uploaded_uri"] = {
                        "1:1": data_uri,
                        "9:16": data_uri,
                        "16:9": data_uri,
                    }

            # Uploaded packshot always takes highest priority over AI/stock fallback
            active_hero_uri = st.session_state.get("custom_uploaded_uri") or st.session_state.get("hero_image_uri")

            specs_by_ratio = {s["aspect_ratio"]: dict(s) for s in draft["format_specs"]}
            if promoted_hook:
                for ratio_key in specs_by_ratio:
                    specs_by_ratio[ratio_key]["headline"] = promoted_hook

            row1_left, row1_right = st.columns([1.15, 0.85], gap="large")
            if "1:1" in specs_by_ratio:
                with row1_left:
                    st.caption("Instagram & Quick-Commerce Feed (1:1)")
                    mockups_ui.render_ad_mockup(specs_by_ratio["1:1"], brand_palette, sku_brief, hero_image_uri=active_hero_uri)
                    with st.expander("Art Director Spec (1:1)"):
                        st.caption(specs_by_ratio["1:1"]["visual_layout"])

            if "9:16" in specs_by_ratio:
                with row1_right:
                    st.caption("Stories & Reels Full-Screen Poster (9:16)")
                    mockups_ui.render_ad_mockup(specs_by_ratio["9:16"], brand_palette, sku_brief, hero_image_uri=active_hero_uri)
                    with st.expander("Art Director Spec (9:16)"):
                        st.caption(specs_by_ratio["9:16"]["visual_layout"])

            if "16:9" in specs_by_ratio:
                st.markdown("<div style='height:12px;'></div>", unsafe_allow_html=True)
                st.caption("Web Hero & YouTube Masthead Banner (16:9)")
                mockups_ui.render_ad_mockup(specs_by_ratio["16:9"], brand_palette, sku_brief, hero_image_uri=active_hero_uri)
                with st.expander("Art Director Spec (16:9)"):
                    st.caption(specs_by_ratio["16:9"]["visual_layout"])

            st.markdown("<div style='height:10px;'></div>", unsafe_allow_html=True)
            st.download_button(
                label="Download Compliant Creative Pack (JSON)",
                data=json.dumps(draft, indent=2),
                file_name="compliant_creative_pack.json",
                mime="application/json",
            )

        # SECTION 3: POP / POD COMPETITIVE BENCHMARK
        if show_all or result_section.startswith("03"):
            render_pop_pod_section(market_leader, sku_brief, demo_mode=demo_mode)

        # SECTION 4: FIELD SALES (SFA) REPLENISHMENT & COGNITIVE MEMORY
        if (show_all or result_section.startswith("04")) and render_sfa_and_learning_section is not None:
            render_sfa_and_learning_section(
                category_name=st.session_state.get("category_preset_select", first_category),
                current_brief=sku_brief,
                market_leader=market_leader,
                draft=draft,
                demo_mode=demo_mode,
            )

    # Allows running POP/POD or Field SFA independently even before running Creative Audit
    else:
        if "pop_pod_result" in st.session_state:
            render_pop_pod_section(market_leader, sku_brief, demo_mode=demo_mode)
        if ("sfa_plan_result" in st.session_state or st.session_state.get("outcome_saved_this_run")) and render_sfa_and_learning_section is not None:
            render_sfa_and_learning_section(
                category_name=st.session_state.get("category_preset_select", first_category),
                current_brief=sku_brief,
                market_leader=market_leader,
                draft=None,
                demo_mode=demo_mode,
            )