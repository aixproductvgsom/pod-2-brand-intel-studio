import streamlit as st


def render_studio_header(delay_s: float = 0.15) -> None:
    html = """
    <style>
      .bmis-header-wrap { display:flex; flex-direction:column; align-items:center; padding:0.15rem 0 1.15rem 0; }
      .bmis-card {
        width:100%; max-width:720px; height:190px; background:linear-gradient(145deg,#1E2930 0%,#243137 55%,#182227 100%);
        position:relative; display:flex; flex-direction:column; align-items:center; justify-content:center;
        border-radius:12px; overflow:hidden; border:1px solid rgba(189,159,103,.25);
        box-shadow:0 14px 36px rgba(0,0,0,.48),0 0 24px rgba(189,159,103,.10);
      }
      .bmis-border { position:absolute; inset:14px; border:1.8px solid #bd9f67; pointer-events:none; }
      .bmis-logo-row {
        display:flex; align-items:center; justify-content:center; height:38px; overflow:hidden;
        animation:bmisLogoUnfold 1.0s cubic-bezier(.22,1,.36,1) __DELAY__ both;
      }
      .bmis-logo1 { height:35px; width:35px; flex-shrink:0; }
      .bmis-logo1 svg { height:100%; width:100%; fill:#bd9f67; }
      .bmis-logo2 {
        height:36px; display:flex; align-items:center; white-space:nowrap;
        font-family:'Orbitron',sans-serif; font-size:clamp(14px,2.1vw,19px); font-weight:700;
        letter-spacing:1.5px; color:transparent; -webkit-text-stroke:1px #bd9f67; margin-left:2px;
      }
      .bmis-logo-sub { margin-top:12px; font-family:'Orbitron',sans-serif; color:#bd9f67; font-size:10px; font-weight:600; text-transform:uppercase; letter-spacing:5.5px; }
      .bmis-bottom-text {
        position:absolute; left:50%; bottom:8px; transform:translateX(-50%); font-family:'JetBrains Mono',monospace;
        font-size:8px; font-weight:600; text-transform:uppercase; white-space:nowrap; padding:0 10px;
        color:#bd9f67; background:#1F2B31; letter-spacing:2px;
      }
      .bmis-hud-strip { display:flex; gap:14px; flex-wrap:wrap; justify-content:center; margin-top:10px; font-family:'JetBrains Mono',monospace; font-size:10.5px; color:#94A3B8; letter-spacing:.8px; }
      .bmis-hud-pill { background:rgba(17,25,34,.85); border:1px solid rgba(189,159,103,.26); border-radius:999px; padding:4px 12px; display:inline-flex; align-items:center; gap:6px; }
      .bmis-dot-cyan { width:6px; height:6px; border-radius:50%; background:#00F5D4; box-shadow:0 0 8px #00F5D4; }
      @keyframes bmisLogoUnfold { from { max-width:36px; opacity:.6; } to { max-width:560px; opacity:1; } }
    </style>

    <div class="bmis-header-wrap">
      <div class="bmis-card">
        <div class="bmis-border"></div>
        <div class="bmis-logo-row">
          <div class="bmis-logo1">
            <svg viewBox="0 0 36 36" xmlns="http://www.w3.org/2000/svg">
              <path d="M5 4h13.5a7.5 7.5 0 0 1 5.6 12.5A8 8 0 0 1 19.5 31H5V4zm5.5 5v6.2h7.2a3.1 3.1 0 0 0 0-6.2h-7.2zm0 11v6.2h8.4a3.1 3.1 0 0 0 0-6.2h-8.4z"/>
              <rect x="5" y="33" width="26" height="3" rx="1.5"/>
            </svg>
          </div>
          <div class="bmis-logo2">BRAND &amp; MARKET INTELLIGENCE</div>
        </div>
        <div class="bmis-logo-sub">Studio &bull; Pod 2</div>
        <span class="bmis-bottom-text">Autonomous FMCG Creative Generation &amp; RAG Compliance Loop</span>
      </div>
      <div class="bmis-hud-strip">
        <span class="bmis-hud-pill"><span class="bmis-dot-cyan"></span>FAISS RAG VECTOR ENGINE: ONLINE</span>
        <span class="bmis-hud-pill"><span class="bmis-dot-cyan"></span>DRAFTER &amp; CRITIC LOOP: ARMED</span>
        <span class="bmis-hud-pill"><span class="bmis-dot-cyan"></span>POP / POD BENCHMARK: ACTIVE</span>
      </div>
    </div>
    """
    rendered = html.replace("__DELAY__", f"{delay_s:.2f}s")
    st.markdown(" ".join(line.strip() for line in rendered.splitlines() if line.strip()), unsafe_allow_html=True)
