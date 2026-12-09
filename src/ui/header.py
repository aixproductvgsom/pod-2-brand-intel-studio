# From Uiverse.io by Smit-Prajapati - https://uiverse.io/Smit-Prajapati/spicy-rat-83
# MIT License, Copyright (c) Smit-Prajapati (Smit Prajapati)

import streamlit as st


def render_studio_header(delay_s: float = 0.15) -> None:
    html = """
    <style>
      .bmis-header-wrap {
        display: flex;
        flex-direction: column;
        align-items: center;
        justify-content: center;
        padding: 0.25rem 0 1.25rem 0;
      }
      .bmis-card {
        width: 100%;
        max-width: 660px;
        height: 195px;
        background: #243137;
        position: relative;
        display: grid;
        place-content: center;
        border-radius: 10px;
        overflow: hidden;
        transition: all 0.5s ease-in-out;
        cursor: default;
        box-shadow: 0 10px 26px rgba(36, 49, 55, 0.16);
      }
      .bmis-border {
        position: absolute;
        inset: 0px;
        border: 2px solid #bd9f67;
        opacity: 0;
        transform: rotate(10deg);
        pointer-events: none;
        animation: bmisFrameLock 0.8s cubic-bezier(0.16,1,0.3,1) __DELAY__ forwards;
      }
      .bmis-bottom-text {
        position: absolute;
        left: 50%;
        bottom: 11px;
        transform: translateX(-50%);
        font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
        font-size: 7px;
        font-weight: 600;
        text-transform: uppercase;
        white-space: nowrap;
        padding: 0px 8px;
        color: #bd9f67;
        background: #243137;
        opacity: 0;
        letter-spacing: 5px;
        transition: all 0.5s ease-in-out;
      }
      .bmis-content {
        transition: all 0.5s ease-in-out;
      }
      .bmis-content .bmis-logo {
        height: 38px;
        position: relative;
        width: 36px;
        overflow: hidden;
        animation: bmisLogoUnfold 1.05s cubic-bezier(0.22,1,0.36,1) __DELAY__ forwards;
      }
      .bmis-content .bmis-logo .bmis-logo1 {
        height: 36px;
        width: 36px;
        position: absolute;
        left: 0;
        top: 1px;
      }
      .bmis-content .bmis-logo .bmis-logo1 svg {
        height: 100%;
        width: 100%;
        fill: #bd9f67;
      }
      .bmis-content .bmis-logo .bmis-logo2 {
        height: 36px;
        position: absolute;
        left: 34px;
        top: 0;
        display: flex;
        align-items: center;
        white-space: nowrap;
        font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
        font-size: 20px;
        font-weight: 700;
        letter-spacing: 1.6px;
        color: transparent;
        -webkit-text-stroke: 1px #bd9f67;
      }
      .bmis-content .bmis-logo .bmis-trail {
        position: absolute;
        right: 0;
        height: 100%;
        width: 100%;
        opacity: 0;
        pointer-events: none;
      }
      .bmis-content .bmis-logo-bottom-text {
        position: absolute;
        left: 50%;
        top: 50%;
        transform: translate(-50%, -50%);
        margin-top: 32px;
        font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
        color: #bd9f67;
        white-space: nowrap;
        font-size: 10px;
        font-weight: 600;
        text-transform: uppercase;
        opacity: 0;
        letter-spacing: 1px;
        transition: all 0.5s ease-in-out 0.45s;
      }
      .bmis-card:hover {
        border-radius: 0;
        transform: scale(1.03);
      }
      .bmis-card:hover .bmis-logo {
        width: 440px;
        animation: bmis-opacity 1s ease-in-out;
      }
      .bmis-card:hover .bmis-border {
        inset: 15px;
        opacity: 1;
        transform: rotate(0);
      }
      .bmis-card:hover .bmis-bottom-text {
        letter-spacing: 2px;
        opacity: 1;
        transform: translateX(-50%);
      }
      .bmis-card:hover .bmis-content .bmis-logo-bottom-text {
        opacity: 1;
        letter-spacing: 6px;
      }
      .bmis-card:hover .bmis-trail {
        animation: bmis-trail 1s ease-in-out;
      }
      @keyframes bmis-opacity {
        0% { border-right: 1px solid transparent; }
        10% { border-right: 1px solid #bd9f67; }
        80% { border-right: 1px solid #bd9f67; }
        100% { border-right: 1px solid transparent; }
      }
      @keyframes bmisLogoUnfold { from { width:36px; } to { width:min(505px,84vw); } }
      @keyframes bmisFrameLock { from { inset:0px; opacity:0; transform:rotate(8deg); } to { inset:14px; opacity:1; transform:rotate(0deg); } }
      @keyframes bmisSubLock { from { opacity:0; letter-spacing:1px; } to { opacity:1; letter-spacing:6px; } }
      @keyframes bmisBottomLock { from { opacity:0; letter-spacing:5px; } to { opacity:1; letter-spacing:2px; } }
      .bmis-hud-strip { display:flex; gap:18px; flex-wrap:wrap; justify-content:center; margin-top:10px; font-family:'JetBrains Mono',monospace; font-size:10.5px; color:#94A3B8; letter-spacing:.8px; }
      .bmis-hud-pill { background:rgba(17,25,34,.85); border:1px solid rgba(189,159,103,.26); border-radius:999px; padding:4px 12px; display:inline-flex; align-items:center; gap:6px; }
      .bmis-dot-cyan { width:6px; height:6px; border-radius:50%; background:#00F5D4; box-shadow:0 0 8px #00F5D4; }
      @keyframes bmis-trail {
        0% { background: linear-gradient(90deg, rgba(189, 159, 103, 0) 90%, rgb(189, 159, 103) 100%); opacity: 0; }
        30% { background: linear-gradient(90deg, rgba(189, 159, 103, 0) 70%, rgb(189, 159, 103) 100%); opacity: 1; }
        70% { background: linear-gradient(90deg, rgba(189, 159, 103, 0) 70%, rgb(189, 159, 103) 100%); opacity: 1; }
        95% { background: linear-gradient(90deg, rgba(189, 159, 103, 0) 90%, rgb(189, 159, 103) 100%); opacity: 0; }
      }
    </style>
    <div class="bmis-header-wrap">
      <div class="bmis-card">
        <div class="bmis-border"></div>
        <div class="bmis-content">
          <div class="bmis-logo">
            <div class="bmis-logo1">
              <svg viewBox="0 0 36 36" xmlns="http://www.w3.org/2000/svg">
                <path d="M5 4h13.5a7.5 7.5 0 0 1 5.6 12.5A8 8 0 0 1 19.5 31H5V4zm5.5 5v6.2h7.2a3.1 3.1 0 0 0 0-6.2h-7.2zm0 11v6.2h8.4a3.1 3.1 0 0 0 0-6.2h-8.4z"/>
                <rect x="5" y="33" width="26" height="3" rx="1.5"/>
              </svg>
            </div>
            <div class="bmis-logo2">BRAND &amp; MARKET INTELLIGENCE</div>
            <span class="bmis-trail"></span>
          </div>
          <span class="bmis-logo-bottom-text">Studio &bull; Pod 2</span>
        </div>
        <span class="bmis-bottom-text">Autonomous FMCG Creative Generation &amp; RAG Compliance Loop</span>
      </div>
      <div class="bmis-hud-strip">
        <span class="bmis-hud-pill"><span class="bmis-dot-cyan"></span>FAISS RAG VECTOR ENGINE: ONLINE</span>
        <span class="bmis-hud-pill"><span class="bmis-dot-cyan"></span>DRAFTER &amp; CRITIC LOOP: ARMED</span>
        <span class="bmis-hud-pill"><span class="bmis-dot-cyan"></span>POP / POD BENCHMARK: ACTIVE</span>
      </div>
    </div>
    """
    rendered = html.replace("__DELAY__", f"{delay_s:.2f}s").replace("__DELAY_SUB__", f"{delay_s + 0.35:.2f}s")
    st.markdown(" ".join(line.strip() for line in rendered.splitlines()), unsafe_allow_html=True)