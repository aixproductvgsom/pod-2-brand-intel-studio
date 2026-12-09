# From Uiverse.io by SelfMadeSystem - https://uiverse.io/SelfMadeSystem/smart-termite-74
# MIT License, Copyright (c) SelfMadeSystem (SelfMadeSystem)

import streamlit as st


def render_page_background() -> None:
    html = """
    <style>
      [data-testid="stAppViewContainer"],
      [data-testid="stHeader"] {
        background: transparent !important;
      }

      [data-testid="stMain"] {
        position: relative;
        z-index: 1;
      }

      [data-testid="stMainBlockContainer"] {
        background: rgba(255, 255, 255, 0.90);
        backdrop-filter: blur(10px);
        -webkit-backdrop-filter: blur(10px);
        border-radius: 20px;
        padding: 2rem 2.25rem;
        margin-top: 1rem;
        margin-bottom: 2rem;
        box-shadow: 0 16px 40px rgba(0, 0, 0, 0.35);
      }

      .bmis-page-bg {
        position: fixed;
        inset: -1em;
        z-index: 0;
        pointer-events: none;
        --c: 7px;
        background-color: #000;
        background-image:
          radial-gradient(circle at 50% 50%, #0000 1.5px, #000 0 var(--c), #0000 var(--c)),
          radial-gradient(circle at 50% 50%, #0000 1.5px, #000 0 var(--c), #0000 var(--c)),
          radial-gradient(circle at 50% 50%, #f00, #f000 60%),
          radial-gradient(circle at 50% 50%, #ff0, #ff00 60%),
          radial-gradient(circle at 50% 50%, #0f0, #0f00 60%),
          radial-gradient(ellipse at 50% 50%, #00f, #00f0 60%);
        background-size:
          12px 20.7846097px,
          12px 20.7846097px,
          200% 200%,
          200% 200%,
          200% 200%,
          200% 20.7846097px;
        --p: 0px 0px, 6px 10.39230485px;
        background-position:
          var(--p),
          0% 0%,
          0% 0%,
          0% 0px;
        animation:
          bmis-bg-wee 40s linear infinite,
          bmis-bg-filt 6s linear infinite;
      }

      @keyframes bmis-bg-filt {
        0% {
          filter: hue-rotate(0deg);
        }
        to {
          filter: hue-rotate(360deg);
        }
      }

      @keyframes bmis-bg-wee {
        0% {
          background-position:
            var(--p),
            800% 400%,
            1000% -400%,
            -1200% -600%,
            400% 41.5692194px;
        }
        to {
          background-position:
            var(--p),
            0% 0%,
            0% 0%,
            0% 0%,
            0% 0%;
        }
      }
    </style>
    <div class="bmis-page-bg"></div>
    """
    st.markdown(" ".join(line.strip() for line in html.splitlines()), unsafe_allow_html=True)