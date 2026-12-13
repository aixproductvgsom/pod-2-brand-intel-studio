import time

import streamlit as st


def trigger_boot_replay() -> None:
    """Reset the boot timer and increment the animation nonce for clean replays."""
    st.session_state["boot_started_at"] = time.monotonic()
    st.session_state["boot_nonce"] = st.session_state.get("boot_nonce", 0) + 1


def render_page_background(enable_boot: bool = True) -> bool:
    """Render the fail-safe robotic boot sequence and Cyber-Obsidian HUD theme."""
    now = time.monotonic()
    if "boot_started_at" not in st.session_state:
        st.session_state["boot_started_at"] = now
        st.session_state["boot_nonce"] = 1

    nonce = st.session_state.get("boot_nonce", 1)
    play_boot = enable_boot and ((now - st.session_state["boot_started_at"]) < 1.2)

    reveal_css = ""
    boot_markup = ""

    if play_boot:
        reveal_css = f"""
        @keyframes bmisRevealUp_{nonce} {{
          0% {{ opacity: 0; transform: translateY(20px); }}
          100% {{ opacity: 1; transform: translateY(0); }}
        }}
        .bmis-header-wrap {{
          animation: bmisRevealUp_{nonce} 0.65s cubic-bezier(0.16, 1, 0.3, 1) 2.75s backwards;
        }}
        [data-testid="stTabs"] {{
          animation: bmisRevealUp_{nonce} 0.70s cubic-bezier(0.16, 1, 0.3, 1) 2.95s backwards;
        }}
        """

        boot_markup = f"""
        <div class="bmis-boot-stage active-{nonce}" aria-hidden="true">
          <div class="bmis-shutter-top"></div>
          <div class="bmis-shutter-bot"></div>
          <div class="bmis-hud-layer">
            <div class="bmis-scanline"></div>
            <div class="bmis-boot-core">
              <svg class="bmis-reticle" width="120" height="120" viewBox="0 0 128 128">
                <circle cx="64" cy="64" r="58" fill="none" stroke="rgba(189,159,103,0.24)" stroke-width="1.2" stroke-dasharray="8 6"/>
                <circle class="bmis-ring-cw" cx="64" cy="64" r="46" fill="none" stroke="#BD9F67" stroke-width="2.4" stroke-dasharray="56 20 14 20"/>
                <circle class="bmis-ring-ccw" cx="64" cy="64" r="34" fill="none" stroke="#00F5D4" stroke-width="1.8" stroke-dasharray="32 18"/>
                <polygon points="64,46 80,64 64,82 48,64" fill="rgba(0,245,212,0.12)" stroke="#00F5D4" stroke-width="1.6"/>
              </svg>
              <div class="bmis-sys-tag">[ SYS.BOOT // POD-02 AUTONOMOUS NEURAL ENGINE ]</div>
              <div class="bmis-welcome-pre">WELCOMING TO</div>
              <div class="bmis-welcome-main">MARKET INTELLIGENCE STUDIO</div>
              <div class="bmis-telemetry-logs">
                <div>&gt; [01] FAISS REGULATORY VECTOR CORE .......... <span>ONLINE</span></div>
                <div>&gt; [02] DRAFTER &amp; CRITIC COMPLIANCE LOOP ...... <span>ARMED</span></div>
                <div>&gt; [03] POP / POD COMPETITIVE MATRIX .......... <span>LOCKED</span></div>
              </div>
              <div class="bmis-prog-track"><div class="bmis-prog-fill"></div></div>
            </div>
          </div>
        </div>
        """

    style_block = f"""
    <style>
      
      @import url('https://fonts.googleapis.com/css2?family=JetBrains+Mono:wght@400;500;700&family=Orbitron:wght@600;700;800;900&family=Plus+Jakarta+Sans:wght@400;500;600;700&display=swap');

      :root {{
        --bg-void: #060A10;
        --bg-glass: rgba(16, 24, 34, 0.92);
        --gold-primary: #BD9F67;
        --cyan-neon: #00F5D4;
        --text-main: #F1F5F9;
        --border-gold: rgba(189, 159, 103, 0.32);
      }}

      html, body, [data-testid="stApp"], [data-testid="stAppViewContainer"] {{
        background-color: var(--bg-void) !important;
        background-image:
          radial-gradient(circle at 16% 14%, rgba(189, 159, 103, 0.11) 0%, transparent 38%),
          radial-gradient(circle at 84% 80%, rgba(0, 245, 212, 0.08) 0%, transparent 42%),
          linear-gradient(rgba(189, 159, 103, 0.045) 1px, transparent 1px),
          linear-gradient(90deg, rgba(0, 245, 212, 0.038) 1px, transparent 1px) !important;
        background-size: 100% 100%, 100% 100%, 42px 42px, 42px 42px !important;
        color: var(--text-main) !important;
        font-family: 'Plus Jakarta Sans', sans-serif !important;
      }}

      [data-testid="stHeader"] {{ background: rgba(6, 10, 16, 0.78) !important; }}
      [data-testid="stMainBlockContainer"] {{ opacity: 1 !important; padding-top: 1.4rem !important; padding-bottom: 2.5rem !important; }}

      @keyframes bmisStageLife_{nonce} {{
        0%, 88% {{ opacity: 1; visibility: visible; }}
        100% {{ opacity: 0; visibility: hidden; }}
      }}
      @keyframes bmisShutterTop_{nonce} {{
        0%, 68% {{ transform: translateY(0%); }}
        100% {{ transform: translateY(-105%); }}
      }}
      @keyframes bmisShutterBot_{nonce} {{
        0%, 68% {{ transform: translateY(0%); }}
        100% {{ transform: translateY(105%); }}
      }}
      @keyframes bmisCoreLife_{nonce} {{
        0% {{ opacity: 0; transform: scale(0.95); }}
        14%, 64% {{ opacity: 1; transform: scale(1); }}
        88%, 100% {{ opacity: 0; transform: translateY(-28px) scale(1.03); }}
      }}
      @keyframes bmisProgFill_{nonce} {{
        0% {{ width: 0%; }}
        45% {{ width: 58%; }}
        75% {{ width: 94%; }}
        100% {{ width: 100%; }}
      }}
      @keyframes bmisSpinCW {{ to {{ transform: rotate(360deg); }} }}
      @keyframes bmisSpinCCW {{ to {{ transform: rotate(-360deg); }} }}
      @keyframes bmisScanMove {{
        0% {{ top: 6%; opacity: 0; }}
        15%, 85% {{ opacity: 0.85; }}
        100% {{ top: 94%; opacity: 0; }}
      }}

      .bmis-boot-stage {{
        position: fixed; inset: 0; width: 100vw; height: 100vh;
        z-index: 999995; pointer-events: none; overflow: hidden;
        opacity: 0; visibility: hidden;
      }}
      .bmis-boot-stage.active-{nonce} {{ animation: bmisStageLife_{nonce} 3.55s linear; }}
      .bmis-shutter-top, .bmis-shutter-bot {{
        position: absolute; left: 0; right: 0; height: 50.6vh;
        background-color: #04070C;
      }}
      .bmis-shutter-top {{
        top: 0; border-bottom: 1.5px solid rgba(0, 245, 212, 0.45);
        animation: bmisShutterTop_{nonce} 3.45s cubic-bezier(0.76, 0, 0.24, 1);
      }}
      .bmis-shutter-bot {{
        bottom: 0; border-top: 1.5px solid rgba(189, 159, 103, 0.55);
        animation: bmisShutterBot_{nonce} 3.45s cubic-bezier(0.76, 0, 0.24, 1);
      }}
      .bmis-hud-layer {{
        position: absolute; inset: 0; display: flex;
        align-items: center; justify-content: center; padding: 24px;
        animation: bmisCoreLife_{nonce} 3.35s cubic-bezier(0.22, 1, 0.36, 1);
      }}
      .bmis-scanline {{
        position: absolute; left: 6%; right: 6%; height: 2px;
        background: linear-gradient(90deg, transparent, #00F5D4 35%, #BD9F67 65%, transparent);
        animation: bmisScanMove 1.9s ease-in-out infinite;
      }}
      .bmis-boot-core {{
        text-align: center; max-width: 780px;
        background: radial-gradient(circle, rgba(12,20,31,0.94), rgba(4,7,12,0.72));
        padding: 30px 38px; border-radius: 20px;
        border: 1px solid rgba(189,159,103,0.32);
      }}
      .bmis-reticle {{ display: block; margin: 0 auto 14px; }}
      .bmis-ring-cw {{ transform-origin: 64px 64px; animation: bmisSpinCW 3s linear infinite; }}
      .bmis-ring-ccw {{ transform-origin: 64px 64px; animation: bmisSpinCCW 2s linear infinite; }}
      .bmis-sys-tag {{ font-family: 'JetBrains Mono', monospace; font-size: 11px; color: #00F5D4; letter-spacing: 2.2px; margin-bottom: 10px; }}
      .bmis-welcome-pre {{ font-family: 'Orbitron', sans-serif; font-size: 14px; color: #94A3B8; letter-spacing: 0.30em; margin-bottom: 6px; }}
      .bmis-welcome-main {{ font-family: 'Orbitron', sans-serif; font-size: clamp(22px,3.3vw,38px); font-weight: 900; background: linear-gradient(90deg,#BD9F67,#FFF3D6 48%,#00F5D4); -webkit-background-clip: text; -webkit-text-fill-color: transparent; }}
      .bmis-telemetry-logs {{ margin:16px auto 0; display:inline-flex; flex-direction:column; align-items:flex-start; gap:4px; font-family:'JetBrains Mono',monospace; font-size:11px; color:#94A3B8; }}
      .bmis-telemetry-logs span {{ color:#00F5D4; font-weight:700; }}
      .bmis-prog-track {{ width:min(340px,74vw); height:4px; background:rgba(148,163,184,.18); border-radius:999px; margin:18px auto 0; overflow:hidden; }}
      .bmis-prog-fill {{ height:100%; background:linear-gradient(90deg,#BD9F67,#00F5D4); box-shadow:0 0 12px #00F5D4; animation:bmisProgFill_{nonce} 2.4s ease forwards; }}

      {reveal_css}

      [data-testid="stSidebar"] {{ background:linear-gradient(180deg,#090E15,#111A24)!important; border-right:1px solid var(--border-gold)!important; }}
      h1,h2,h3,h4 {{ font-family:'Orbitron',sans-serif!important; letter-spacing:.04em!important; color:#F8FAFC!important; }}
      label,[data-testid="stWidgetLabel"] p {{ color:#CBD5E1!important; font-weight:600!important; }}
      [data-testid="stVerticalBlockBorderWrapper"] {{ background:var(--bg-glass)!important; border:1px solid var(--border-gold)!important; border-radius:14px!important; }}
      textarea,input,[data-baseweb="select"]>div {{ background-color:rgba(8,13,19,.94)!important; border:1px solid rgba(189,159,103,.34)!important; color:#F8FAFC!important; border-radius:10px!important; }}
      button[kind="primary"] {{ background:linear-gradient(90deg,#1E2B33,#2C3E47 45%,#BD9F67)!important; color:#FFF!important; font-family:'Orbitron',sans-serif!important; border:1px solid #BD9F67!important; border-radius:10px!important; }}
      /* Hide Streamlit Deploy button & top decoration line for native SaaS look */
      [data-testid="stAppDeployButton"],
      [data-testid="stDecoration"] {{
        display: none !important;
      }}

      /* Crisp Glass KPI Metric Cards (Fixes floating plain numbers in Power BI, Audit & SFA) */
      [data-testid="stMetric"] {{
        background: linear-gradient(145deg, rgba(17, 25, 36, 0.96), rgba(10, 15, 23, 0.96)) !important;
        border: 1px solid rgba(189, 159, 103, 0.30) !important;
        border-top: 2.5px solid #BD9F67 !important;
        border-radius: 12px !important;
        padding: 14px 18px !important;
        box-shadow: 0 8px 24px rgba(0, 0, 0, 0.35) !important;
      }}
      [data-testid="stMetricLabel"] p {{
        font-family: 'JetBrains Mono', monospace !important;
        font-size: 11px !important;
        text-transform: uppercase !important;
        letter-spacing: 0.08em !important;
        color: #94A3B8 !important;
      }}
      [data-testid="stMetricValue"] {{
        font-family: 'Orbitron', sans-serif !important;
        font-size: 1.55rem !important;
        font-weight: 700 !important;
        color: #F8FAFC !important;
      }}

      /* Tame oversized Orbitron h2/h3 subheaders so long titles never wrap awkwardly */
      /* 4-Tier Visual Hierarchy for Headers & Subheaders */
      
      /* Tier 1 (st.title / h1): Gold-to-White Gradient Hero Title */
      h1 {{
        font-family: 'Orbitron', sans-serif !important;
        font-size: 1.85rem !important;
        font-weight: 800 !important;
        letter-spacing: 0.06em !important;
        background: linear-gradient(90deg, #FFF3D6 0%, #BD9F67 55%, #00F5D4 100%) !important;
        -webkit-background-clip: text !important;
        -webkit-text-fill-color: transparent !important;
        padding-bottom: 0.35rem !important;
        border-bottom: 1px solid rgba(189, 159, 103, 0.35) !important;
        margin-top: 1.2rem !important;
        margin-bottom: 1rem !important;
      }}

      /* Tier 2 (st.header / h2): Major Stage Header — Gold Left Bar + Bottom Rule */
      h2 {{
        font-family: 'Orbitron', sans-serif !important;
        font-size: 1.32rem !important;
        font-weight: 700 !important;
        letter-spacing: 0.045em !important;
        color: #F8FAFC !important;
        border-left: 4px solid #BD9F67 !important;
        border-bottom: 1px solid rgba(189, 159, 103, 0.18) !important;
        background: linear-gradient(90deg, rgba(189, 159, 103, 0.10) 0%, transparent 65%) !important;
        padding: 8px 14px !important;
        border-radius: 0 8px 8px 0 !important;
        margin-top: 1.6rem !important;
        margin-bottom: 0.75rem !important;
      }}

      /* Tier 3 (st.subheader / h3): Module Subheader — Clean Sans-Serif + Cyan Accent Pill */
      h3 {{
        font-family: 'Plus Jakarta Sans', sans-serif !important;
        font-size: 1.08rem !important;
        font-weight: 700 !important;
        letter-spacing: 0.015em !important;
        color: #E2E8F0 !important;
        border-left: 3px solid #00F5D4 !important;
        padding-left: 11px !important;
        margin-top: 1.15rem !important;
        margin-bottom: 0.5rem !important;
      }}

      /* Tier 4 (#### markdown / h4): Card & Matrix Micro-Header — Monospace Gold Caps */
      h4 {{
        font-family: 'JetBrains Mono', monospace !important;
        font-size: 0.80rem !important;
        font-weight: 700 !important;
        text-transform: uppercase !important;
        letter-spacing: 0.12em !important;
        color: #BD9F67 !important;
        margin-top: 0.75rem !important;
        margin-bottom: 0.4rem !important;
      }}
      /* ==========================================================================
         WORLD-CLASS ENTERPRISE TYPOGRAPHY, MARGINS & PADDING SYSTEM
         ========================================================================== */
      @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=JetBrains+Mono:wght@500;600;700&family=Space+Grotesk:wght@500;600;700&display=swap');

      /* 1. Centered Macro Layout & Breathing Gutters */
      .block-container {{
        max-width: 1340px !important;
        padding-top: 1.6rem !important;
        padding-bottom: 4.5rem !important;
        padding-left: 2.4rem !important;
        padding-right: 2.4rem !important;
      }}

      /* 2. Global Body Copy & Clean Readability */
      html, body, [class*="css"], p, li, div {{
        font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif;
        -webkit-font-smoothing: antialiased;
      }}

      /* 3. Spacious Bordered Glass Containers (Fixes cramped form walls) */
      [data-testid="stVerticalBlockBorderWrapper"] > div {{
        background: linear-gradient(160deg, rgba(16, 23, 33, 0.92) 0%, rgba(10, 15, 22, 0.95) 100%) !important;
        border: 1px solid rgba(189, 159, 103, 0.26) !important;
        border-radius: 16px !important;
        padding: 22px 26px !important;
        margin-top: 6px !important;
        margin-bottom: 16px !important;
        box-shadow: 0 14px 36px rgba(0, 0, 0, 0.38) !important;
      }}

      /* 4. Expander Drawer Polish (Power BI Builder, Photo Studio, Audit Logs) */
      [data-testid="stExpander"] {{
        background: rgba(14, 21, 30, 0.90) !important;
        border: 1px solid rgba(189, 159, 103, 0.25) !important;
        border-radius: 13px !important;
        margin-bottom: 16px !important;
        overflow: hidden !important;
      }}
      [data-testid="stExpander"] summary {{
        padding: 13px 18px !important;
        font-family: 'Space Grotesk', sans-serif !important;
        font-size: 0.95rem !important;
        font-weight: 600 !important;
        letter-spacing: 0.02em !important;
        color: #F1F5F9 !important;
      }}
      [data-testid="stExpanderDetails"] {{
        padding: 10px 20px 20px 20px !important;
      }}

      /* 5. Crisp Robotic Micro-Labels Above Every Input */
      [data-testid="stWidgetLabel"] p {{
        font-family: 'JetBrains Mono', monospace !important;
        font-size: 0.74rem !important;
        font-weight: 600 !important;
        text-transform: uppercase !important;
        letter-spacing: 0.075em !important;
        color: #CBD5E1 !important;
        margin-bottom: 6px !important;
      }}

      /* 6. Inputs, Textareas & Selectboxes — Generous Internal Padding & Line Height */
      [data-baseweb="input"] > div,
      [data-baseweb="select"] > div,
      [data-baseweb="textarea"] {{
        background-color: rgba(8, 13, 20, 0.88) !important;
        border: 1px solid rgba(148, 163, 184, 0.26) !important;
        border-radius: 10px !important;
        transition: border-color 0.2s ease, box-shadow 0.2s ease !important;
      }}
      [data-baseweb="input"]:focus-within > div,
      [data-baseweb="select"]:focus-within > div,
      [data-baseweb="textarea"]:focus-within {{
        border-color: #BD9F67 !important;
        box-shadow: 0 0 0 2px rgba(189, 159, 103, 0.18) !important;
      }}
      textarea, input[type="text"] {{
        font-family: 'Inter', sans-serif !important;
        font-size: 0.91rem !important;
        line-height: 1.58 !important;
        color: #F1F5F9 !important;
        padding: 10px 13px !important;
      }}

      /* 7. Technical Numbers on KPI Cards (Space Grotesk instead of stretched Orbitron) */
      [data-testid="stMetric"] {{
        padding: 16px 20px !important;
        border-radius: 13px !important;
      }}
      [data-testid="stMetricValue"] {{
        font-family: 'Space Grotesk', sans-serif !important;
        font-size: 1.72rem !important;
        font-weight: 700 !important;
        letter-spacing: -0.02em !important;
        color: #F8FAFC !important;
      }}

      /* 8. Primary & Secondary Buttons — Sleek Height, Letter-Spacing & Hover Lift */
      .stButton > button {{
        font-family: 'Space Grotesk', sans-serif !important;
        font-weight: 600 !important;
        font-size: 0.94rem !important;
        letter-spacing: 0.03em !important;
        border-radius: 11px !important;
        padding: 0.62rem 1.25rem !important;
        min-height: 46px !important;
        margin-top: 4px !important;
        transition: transform 0.15s ease, box-shadow 0.2s ease !important;
      }}
      .stButton > button:hover {{
        transform: translateY(-1px) !important;
      }}

      /* 9. Sidebar Spacing & Clean Typography */
      [data-testid="stSidebar"] .block-container {{
        padding: 1.6rem 1.25rem !important;
      }}
      [data-testid="stSidebar"] h3 {{
        font-family: 'Space Grotesk', sans-serif !important;
        font-size: 1.05rem !important;
        letter-spacing: 0.04em !important;
        text-transform: uppercase !important;
        border-left: 3px solid #BD9F67 !important;
        padding-left: 10px !important;
      }}
    </style>
    """

    st.markdown("\n".join(line.strip() for line in style_block.splitlines() if line.strip()), unsafe_allow_html=True)
    if play_boot:
        st.markdown("\n".join(line.strip() for line in boot_markup.splitlines() if line.strip()), unsafe_allow_html=True)

    return play_boot
