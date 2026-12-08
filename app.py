import json
import base64
import os
import re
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
        }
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
                "cta_text": "Shop Now"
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
        ]
    }
}

is_embed = st.query_params.get("mode") == "embed"

st.set_page_config(
    page_title="Pod 2 | Brand & Market Intelligence Studio",
    page_icon="🌿",
    layout="wide",
    initial_sidebar_state="collapsed" if is_embed else "expanded",
)

def render_palette_swatches(palette_text: str) -> None:
    hex_codes = re.findall(r"#[0-9A-Fa-f]{6}", palette_text)
    if not hex_codes:
        return
    cols = st.columns(len(hex_codes))
    for col, code in zip(cols, hex_codes):
        col.markdown(
            f"<div style='background:{code};height:28px;border-radius:6px;border:1px solid #ccc;'></div>"
            f"<div style='text-align:center;font-size:12px;margin-top:4px;font-family:monospace;'>{code.upper()}</div>",
            unsafe_allow_html=True,
        )

def _extract_pack_details(sku_brief: str) -> dict:
    # 1. Price (e.g., Rs. 520/kg -> ₹520/kg, Rs. 40 -> ₹40)
    price_match = re.search(r"(?:Rs\.?|₹)\s*(\d+(?:/\w+)?)", sku_brief, re.IGNORECASE)
    price_tag = f"₹{price_match.group(1)}" if price_match else "₹40"

    # 2. Net weight / pack unit
    unit_match = re.search(r"\b(\d+\s*(?:ml|l|g|kg))\b", sku_brief, re.IGNORECASE)
    if unit_match:
        net_wt = unit_match.group(1).replace(" ", "")
    elif "/kg" in sku_brief.lower():
        net_wt = "1 kg"
    else:
        net_wt = "Standard Pack"

    # 3. Brand / Shop Name & Product Label
    quoted = re.search(r"['\"]([^'\"]+)['\"]", sku_brief)
    before_launch = re.search(r"^(.*?)\s+Launch Campaign", sku_brief, re.IGNORECASE)

    if quoted:
        clean_title = re.sub(r"\([^)]*\)", "", quoted.group(1)).strip()
        words = clean_title.split()
        brand_label = words[0].upper() if words else "BRAND"
        product_label = " ".join(words[1:3]).upper() if len(words) > 1 else "SPECIAL SKU"
    elif before_launch:
        shop_words = [w for w in before_launch.group(1).split() if w.lower() not in {"the", "a", "an", "for"}]
        brand_label = " ".join(shop_words[:2]).upper() if shop_words else "BRAND"
        prod_match = re.search(r"\bwith\s+([A-Za-z0-9\s&-]+?)(?:\s+at\b|\s+for\b|,|\.)", sku_brief, re.IGNORECASE)
        product_label = prod_match.group(1).strip().upper()[:18] if prod_match else " ".join(shop_words[2:4]).upper()
    else:
        words = [w for w in re.findall(r"[A-Za-z0-9&]+", sku_brief) if w.lower() not in {"launch", "campaign", "for", "with"}]
        brand_label = " ".join(words[:2]).upper() if words else "BRAND"
        product_label = " ".join(words[2:4]).upper() if len(words) > 2 else "NEW LAUNCH"

    return {
        "brand": brand_label[:14],
        "product": (product_label or "SPECIAL PACK")[:16],
        "price": price_tag,
        "net_wt": net_wt,
    }


def render_ad_mockup(spec: dict, palette_text: str, sku_brief: str = "") -> None:
    colors = re.findall(r"#[0-9A-Fa-f]{6}", palette_text)
    primary = colors[0] if len(colors) > 0 else "#1B4332"
    surface = colors[1] if len(colors) > 1 else "#F4EFE6"
    accent = colors[2] if len(colors) > 2 else "#E07A5F"
    ink = colors[3] if len(colors) > 3 else "#1F2933"

    pack = _extract_pack_details(sku_brief)
    ratio = spec.get("aspect_ratio", "1:1")
    headline = spec.get("headline", "")
    cta = spec.get("cta_text", "Shop Now")

    pack_svg = f"""
    <svg width="76" height="100" viewBox="0 0 76 100" xmlns="http://www.w3.org/2000/svg">
      <rect x="14" y="8" width="44" height="6" rx="3" fill="#D1D5DB"/>
      <rect x="10" y="14" width="52" height="74" rx="8" fill="{primary}" stroke="{accent}" stroke-width="2.5"/>
      <rect x="10" y="36" width="52" height="30" fill="{surface}"/>
      <text x="36" y="49" font-size="6.5" font-weight="800" fill="{primary}" text-anchor="middle" font-family="sans-serif">{pack['brand']}</text>
      <text x="36" y="59" font-size="5.3" font-weight="700" fill="{ink}" text-anchor="middle" font-family="sans-serif">{pack['product']}</text>
      <rect x="34" y="10" width="38" height="15" rx="7.5" fill="{accent}"/>
      <text x="53" y="20" font-size="6.5" font-weight="800" fill="#FFFFFF" text-anchor="middle" font-family="sans-serif">{pack['price']}</text>
      <rect x="14" y="88" width="44" height="4" rx="2" fill="#9CA3AF"/>
    </svg>
    """
    pack_svg = "".join(line.strip() for line in pack_svg.splitlines())

    fssai_badge = f"""
    <div style="display:flex;justify-content:flex-end;margin-top:auto;padding-top:6px;">
      <span style="background:{surface};color:{ink};border:1px solid {ink}40;font-size:9px;
      font-weight:700;padding:2px 6px;border-radius:4px;letter-spacing:0.3px;">
        FSSAI Lic. 10026043001 | Net Wt. {pack['net_wt']}
      </span>
    </div>
    """

    if ratio == "16:9":
        card_html = f"""
        <div style="border-radius:12px;overflow:hidden;border:1px solid #D1D5DB;box-shadow:0 4px 14px rgba(0,0,0,0.08);
        display:flex;min-height:220px;font-family:sans-serif;">
          <div style="flex:1.15;background:{primary};color:{surface};padding:16px;display:flex;flex-direction:column;justify-content:space-between;">
            <span style="background:{accent};color:#FFFFFF;font-size:10px;font-weight:700;padding:3px 8px;border-radius:99px;width:fit-content;">
              16:9 BANNER • {pack['brand']}
            </span>
            <div style="font-size:17px;font-weight:800;line-height:1.25;margin:10px 0;">{headline}</div>
            <div style="background:{accent};color:#FFFFFF;font-size:12px;font-weight:700;padding:7px 14px;border-radius:6px;width:fit-content;">
              {cta} →
            </div>
          </div>
          <div style="flex:0.85;background:{surface};padding:12px;display:flex;flex-direction:column;align-items:center;justify-content:space-between;">
            <div style="margin-top:8px;">{pack_svg}</div>
            {fssai_badge}
          </div>
        </div>
        """
    elif ratio == "9:16":
        card_html = f"""
        <div style="border-radius:14px;overflow:hidden;border:1px solid #D1D5DB;box-shadow:0 4px 14px rgba(0,0,0,0.08);
        background:{surface};min-height:380px;display:flex;flex-direction:column;justify-content:space-between;font-family:sans-serif;">
          <div style="background:{ink};color:{surface};padding:10px 14px;display:flex;justify-content:space-between;align-items:center;">
            <span style="font-size:10px;font-weight:700;letter-spacing:0.6px;">9:16 STORY / REELS</span>
            <span style="background:{accent};color:#FFFFFF;font-size:9px;font-weight:700;padding:2px 7px;border-radius:99px;">{pack['net_wt'].upper()}</span>
          </div>
          <div style="padding:16px;text-align:center;display:flex;flex-direction:column;align-items:center;gap:12px;">
            <div style="font-size:18px;font-weight:800;color:{primary};line-height:1.25;">{headline}</div>
            <div style="background:radial-gradient(circle, {accent}33 0%, transparent 70%);padding:10px 24px;border-radius:50%;">
              {pack_svg}
            </div>
            <div style="background:{primary};color:{surface};font-size:12px;font-weight:700;padding:8px 20px;border-radius:99px;">
              {cta}
            </div>
          </div>
          <div style="padding:0 10px 10px 10px;">{fssai_badge}</div>
        </div>
        """
    else:  # 1:1 Square
        card_html = f"""
        <div style="border-radius:12px;overflow:hidden;border:1px solid #D1D5DB;box-shadow:0 4px 14px rgba(0,0,0,0.08);
        background:{surface};min-height:310px;display:flex;flex-direction:column;justify-content:space-between;font-family:sans-serif;">
          <div style="background:{primary};color:{surface};padding:10px 14px;display:flex;justify-content:space-between;align-items:center;">
            <span style="font-size:11px;font-weight:800;letter-spacing:0.5px;">{pack['brand']} • 1:1 FEED</span>
            <span style="background:{accent};color:#FFFFFF;font-size:10px;font-weight:700;padding:2px 8px;border-radius:4px;">{pack['price']}</span>
          </div>
          <div style="padding:14px;display:flex;align-items:center;gap:12px;">
            <div style="flex:1;">
              <div style="font-size:16px;font-weight:800;color:{ink};line-height:1.25;margin-bottom:10px;">{headline}</div>
              <div style="background:{accent};color:#FFFFFF;font-size:11px;font-weight:700;padding:6px 12px;border-radius:6px;width:fit-content;">
                {cta}
              </div>
            </div>
            <div>{pack_svg}</div>
          </div>
          <div style="padding:0 10px 10px 10px;">{fssai_badge}</div>
        </div>
        """

    clean_html = "".join(line.strip() for line in card_html.splitlines())
    st.markdown(clean_html, unsafe_allow_html=True)

CATEGORY_PHOTO_LIBRARY = [
    (
        {"paneer", "curd", "dairy", "milk", "dahi", "yogurt", "ghee", "butter", "cheese"},
        "Fresh Indian Dairy & Paneer",
        "https://images.unsplash.com/photo-1631452180519-c014fe946bc7?auto=format&fit=crop&w=600&q=80",
    ),
    (
        {"mango", "alphonso", "citrus", "orange", "juice", "cooler", "lemon"},
        "Chilled Fruit Beverage",
        "https://images.unsplash.com/photo-1546173159-315724a31696?auto=format&fit=crop&w=600&q=80",
    ),
    (
        {"tea", "iced tea", "tulsi", "ginger", "herbal", "green tea", "matcha"},
        "Herbal Iced Tea",
        "https://images.unsplash.com/photo-1556679343-c7306c1976bc?auto=format&fit=crop&w=600&q=80",
    ),
    (
        {"coffee", "espresso", "latte", "cold brew", "cappuccino"},
        "Cold Brew Coffee",
        "https://images.unsplash.com/photo-1461023058943-07fcbe16d735?auto=format&fit=crop&w=600&q=80",
    ),
    (
        {"snack", "chips", "namkeen", "biscuit", "cookie", "bakery", "cake", "sweet", "mithai"},
        "Artisanal Snacks & Sweets",
        "https://images.unsplash.com/photo-1599490659213-e2b9527bd087?auto=format&fit=crop&w=600&q=80",
    ),
]
DEFAULT_PRODUCT_PHOTO = (
    "FMCG Consumer Product",
    "https://images.unsplash.com/photo-1542838132-92c53300491e?auto=format&fit=crop&w=600&q=80",
)

def _match_product_photo(sku_brief: str) -> tuple[str, str]:
    brief_lower = sku_brief.lower()
    for keywords, label, url in CATEGORY_PHOTO_LIBRARY:
        if any(kw in brief_lower for kw in keywords):
            return label, url
    return DEFAULT_PRODUCT_PHOTO

def generate_ai_hero_image(sku_brief: str) -> str | None:
    """Generates a custom studio product photo matching the brief via Gemini Image."""
    api_key = os.getenv("GOOGLE_API_KEY") or os.getenv("GEMINI_API_KEY")
    if not api_key:
        return None
    try:
        from google import genai

        client = genai.Client(api_key=api_key)
        prompt = (
            f"Clean commercial studio food and beverage product photography for this campaign: {sku_brief}. "
            "Appetizing hero product shot on a clean minimalist surface, natural studio lighting, "
            "photorealistic, zero text, zero words, zero logos, no watermarks."
        )
        response = client.models.generate_content(
            model="gemini-2.5-flash-image",
            contents=prompt,
        )
        for candidate in getattr(response, "candidates", []) or []:
            for part in getattr(candidate.content, "parts", []) or []:
                inline = getattr(part, "inline_data", None)
                if inline and getattr(inline, "data", None):
                    mime = getattr(inline, "mime_type", "image/png") or "image/png"
                    b64 = base64.b64encode(inline.data).decode("utf-8")
                    return f"data:{mime};base64,{b64}"
    except Exception:
        return None
    return None

def _extract_pack_details(sku_brief: str) -> dict:
    price_match = re.search(r"(?:Rs\.?|₹)\s*(\d+(?:/\w+)?)", sku_brief, re.IGNORECASE)
    price_tag = f"₹{price_match.group(1)}" if price_match else "₹40"

    unit_match = re.search(r"\b(\d+\s*(?:ml|l|g|kg))\b", sku_brief, re.IGNORECASE)
    if unit_match:
        net_wt = unit_match.group(1).replace(" ", "")
    elif "/kg" in sku_brief.lower():
        net_wt = "1 kg"
    else:
        net_wt = "Standard Pack"

    quoted = re.search(r"['\"]([^'\"]+)['\"]", sku_brief)
    before_launch = re.search(r"^(.*?)\s+Launch Campaign", sku_brief, re.IGNORECASE)

    if quoted:
        clean_title = re.sub(r"\([^)]*\)", "", quoted.group(1)).strip()
        words = clean_title.split()
        brand_label = words[0].upper() if words else "BRAND"
    elif before_launch:
        shop_words = [w for w in before_launch.group(1).split() if w.lower() not in {"the", "a", "an", "for"}]
        brand_label = " ".join(shop_words[:2]).upper() if shop_words else "BRAND"
    else:
        words = [w for w in re.findall(r"[A-Za-z0-9&]+", sku_brief) if w.lower() not in {"launch", "campaign", "for", "with"}]
        brand_label = " ".join(words[:2]).upper() if words else "BRAND"

    return {
        "brand": brand_label[:16],
        "price": price_tag,
        "net_wt": net_wt,
    }

def render_ad_mockup(spec: dict, palette_text: str, sku_brief: str = "", hero_image_uri: str | None = None) -> None:
    colors = re.findall(r"#[0-9A-Fa-f]{6}", palette_text)
    primary = colors[0] if len(colors) > 0 else "#1B4332"
    surface = colors[1] if len(colors) > 1 else "#F4EFE6"
    accent = colors[2] if len(colors) > 2 else "#E07A5F"
    ink = colors[3] if len(colors) > 3 else "#1F2933"

    pack = _extract_pack_details(sku_brief)
    category_label, fallback_url = _match_product_photo(sku_brief)
    img_src = hero_image_uri or fallback_url

    ratio = spec.get("aspect_ratio", "1:1")
    headline = spec.get("headline", "")
    cta = spec.get("cta_text", "Shop Now")

    def hero_img_tag(height_px: int) -> str:
        return (
            f"<div style='position:relative;width:100%;height:{height_px}px;border-radius:10px;overflow:hidden;"
            f"border:2px solid {accent};box-shadow:0 3px 10px rgba(0,0,0,0.12);background:{primary}18;'>"
            f"<img src='{img_src}' alt='{category_label}' "
            f"style='width:100%;height:100%;object-fit:cover;display:block;' />"
            f"<span style='position:absolute;top:8px;right:8px;background:{accent};color:#FFFFFF;"
            f"font-size:11px;font-weight:800;padding:3px 9px;border-radius:99px;box-shadow:0 2px 6px rgba(0,0,0,0.2);'>"
            f"{pack['price']}</span>"
            f"</div>"
        )

    fssai_badge = f"""
    <div style="display:flex;justify-content:flex-end;margin-top:auto;padding-top:8px;">
      <span style="background:{surface};color:{ink};border:1px solid {ink}40;font-size:9px;
      font-weight:700;padding:2px 6px;border-radius:4px;letter-spacing:0.3px;">
        FSSAI Lic. 10026043001 | Net Wt. {pack['net_wt']}
      </span>
    </div>
    """

    if ratio == "16:9":
        card_html = f"""
        <div style="border-radius:12px;overflow:hidden;border:1px solid #D1D5DB;box-shadow:0 4px 14px rgba(0,0,0,0.08);
        display:flex;min-height:235px;font-family:sans-serif;">
          <div style="flex:1.1;background:{primary};color:{surface};padding:16px;display:flex;flex-direction:column;justify-content:space-between;">
            <span style="background:{accent};color:#FFFFFF;font-size:10px;font-weight:700;padding:3px 8px;border-radius:99px;width:fit-content;">
              16:9 BANNER • {pack['brand']}
            </span>
            <div style="font-size:16px;font-weight:800;line-height:1.25;margin:10px 0;">{headline}</div>
            <div style="background:{accent};color:#FFFFFF;font-size:12px;font-weight:700;padding:7px 14px;border-radius:6px;width:fit-content;">
              {cta} →
            </div>
          </div>
          <div style="flex:0.9;background:{surface};padding:12px;display:flex;flex-direction:column;justify-content:space-between;">
            {hero_img_tag(145)}
            {fssai_badge}
          </div>
        </div>
        """
    elif ratio == "9:16":
        card_html = f"""
        <div style="border-radius:14px;overflow:hidden;border:1px solid #D1D5DB;box-shadow:0 4px 14px rgba(0,0,0,0.08);
        background:{surface};min-height:410px;display:flex;flex-direction:column;justify-content:space-between;font-family:sans-serif;">
          <div style="background:{ink};color:{surface};padding:10px 14px;display:flex;justify-content:space-between;align-items:center;">
            <span style="font-size:10px;font-weight:700;letter-spacing:0.6px;">9:16 STORY • {pack['brand']}</span>
            <span style="background:{accent};color:#FFFFFF;font-size:9px;font-weight:700;padding:2px 7px;border-radius:99px;">{pack['net_wt'].upper()}</span>
          </div>
          <div style="padding:14px;text-align:center;display:flex;flex-direction:column;align-items:center;gap:10px;">
            <div style="font-size:17px;font-weight:800;color:{primary};line-height:1.25;">{headline}</div>
            {hero_img_tag(165)}
            <div style="background:{primary};color:{surface};font-size:12px;font-weight:700;padding:8px 20px;border-radius:99px;">
              {cta}
            </div>
          </div>
          <div style="padding:0 10px 10px 10px;">{fssai_badge}</div>
        </div>
        """
    else:
        card_html = f"""
        <div style="border-radius:12px;overflow:hidden;border:1px solid #D1D5DB;box-shadow:0 4px 14px rgba(0,0,0,0.08);
        background:{surface};min-height:330px;display:flex;flex-direction:column;justify-content:space-between;font-family:sans-serif;">
          <div style="background:{primary};color:{surface};padding:10px 14px;display:flex;justify-content:space-between;align-items:center;">
            <span style="font-size:11px;font-weight:800;letter-spacing:0.5px;">{pack['brand']} • 1:1 FEED</span>
            <span style="background:{accent};color:#FFFFFF;font-size:10px;font-weight:700;padding:2px 8px;border-radius:4px;">{category_label.upper()}</span>
          </div>
          <div style="padding:14px;display:flex;align-items:center;gap:12px;">
            <div style="flex:1;">
              <div style="font-size:15px;font-weight:800;color:{ink};line-height:1.25;margin-bottom:10px;">{headline}</div>
              <div style="background:{accent};color:#FFFFFF;font-size:11px;font-weight:700;padding:6px 12px;border-radius:6px;width:fit-content;">
                {cta}
              </div>
            </div>
            <div style="flex:1;">{hero_img_tag(145)}</div>
          </div>
          <div style="padding:0 10px 10px 10px;">{fssai_badge}</div>
        </div>
        """

    clean_html = "".join(line.strip() for line in card_html.splitlines())
    st.markdown(clean_html, unsafe_allow_html=True)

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
        max_revisions = st.slider("Max Self-Correction Attempts", min_value=1, max_value=4, value=3)
        st.divider()
        st.caption("AIxProduct @ VGSoM | Pod 2")
        st.caption("Engine: LangGraph + FAISS + Gemini")
else:
    demo_mode = False
    use_ai_image = False
    max_revisions = 3

if not is_embed:
    st.title("Brand & Market Intelligence Studio")
    st.caption("Autonomous FMCG Creative Generation & RAG Compliance Auditing Loop")

def parse_rules_md(md_text: str) -> tuple[str, list[dict]]:
    header = "# BRAND & FMCG Compliance Ruleset (v1.0)"
    rows = []
    pattern = re.compile(r"^- \*\*(RULE-\d+)\s*(?:\(([^)]+)\))?:\*\*\s*(.+)$")
    for line in md_text.splitlines():
        stripped = line.strip()
        if stripped.startswith("# "):
            header = stripped
            continue
        match = pattern.match(stripped)
        if match:
            rows.append(
                {
                    "Rule ID": match.group(1),
                    "Category": match.group(2) or "",
                    "Compliance Rule": match.group(3),
                }
            )
    return header, rows


def serialize_rules_md(header: str, rows: list[dict]) -> str:
    lines = [header.strip(), ""]
    for row in rows:
        rid = str(row.get("Rule ID") or "").strip()
        cat = str(row.get("Category") or "").strip()
        desc = str(row.get("Compliance Rule") or "").strip()
        if not rid or not desc:
            continue
        if cat:
            lines.append(f"- **{rid} ({cat}):** {desc}")
        else:
            lines.append(f"- **{rid}:** {desc}")
    return "\n".join(lines) + "\n"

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
        st.session_state["hero_image_uri"] = None
        if not sku_brief.strip():
            st.warning("Enter an SKU campaign brief before running.")
        elif demo_mode:
            with st.spinner("Replaying cached Drafter-Critic compliance run..."):
                time.sleep(0.4)
                st.session_state["last_result"] = DEMO_REPLAY_STATE
                st.session_state["last_elapsed"] = 0.40
                st.session_state["hero_image_uri"] = None
        else:
            with st.spinner("Running LangGraph Drafter-Critic self-auditing loop..."):
                start_t = time.perf_counter()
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
                    result = graph.invoke(initial_state)
                    st.session_state["last_result"] = result
                    st.session_state["last_elapsed"] = round(time.perf_counter() - start_t, 2)
                    if use_ai_image:
                        with st.spinner("Generating custom AI product photography..."):
                            st.session_state["hero_image_uri"] = generate_ai_hero_image(sku_brief.strip())
                    else:
                        st.session_state["hero_image_uri"] = None
                except Exception as exc:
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

        st.subheader("Self-Auditing Trail (Critic Feedback Loop)")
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
            st.subheader("Final Compliant Creative Pack")

            hook_a, hook_b = st.columns(2)
            with hook_a:
                st.info(f"**Hook Variant A (Rational / Benefit-Led)**\n\n{draft['hook_variant_a']}")
            with hook_b:
                st.info(f"**Hook Variant B (Emotional / Occasion-Led)**\n\n{draft['hook_variant_b']}")

            st.markdown("**Primary Ad Copy & Mandatory Footnotes**")
            st.write(draft["promo_copy"])

            st.markdown("**Live Compliant Ad Mockups (Brand-Locked Preview)**")
            spec_cols = st.columns(len(draft["format_specs"]))
            for col, spec in zip(spec_cols, draft["format_specs"]):
                with col:
                    render_ad_mockup(
                        spec,
                        brand_palette,
                        sku_brief,
                        hero_image_uri=st.session_state.get("hero_image_uri"),
                    )
                    with st.expander(f"Art Director Layout Spec ({spec['aspect_ratio']})"):
                        st.caption(spec["visual_layout"])

            st.download_button(
                label="Download Compliant Creative Pack (JSON)",
                data=json.dumps(draft, indent=2),
                file_name="compliant_creative_pack.json",
                mime="application/json",
            )

with tab_rules:
    st.subheader("Brand & Regulatory Rulebook Editor")
    st.caption(
        "Edit any rule inside its input boxes below and click Save. Python formats everything cleanly "
        "into fmcg_claims_rules.md for the FAISS retriever."
    )

    if RULES_FILE.exists():
        raw_md = RULES_FILE.read_text(encoding="utf-8")
        header_line, rule_rows = parse_rules_md(raw_md)

        top_left, top_right = st.columns([1, 2])
        with top_left:
            st.metric("Active Indexed Rules", len(rule_rows))
        with top_right:
            st.markdown("<div style='height:18px;'></div>", unsafe_allow_html=True)
            save_top = st.button("💾 Save All Rule Changes", type="primary", use_container_width=True)

        updated_rows = []
        for idx, row in enumerate(rule_rows):
            uid = f"{idx}_{row['Rule ID']}"
            with st.container(border=True):
                c1, c2, c3 = st.columns([1.1, 2.4, 0.5])
                rid_val = c1.text_input("Rule ID", value=row["Rule ID"], key=f"rid_{uid}")
                cat_val = c2.text_input(
                    "Category",
                    value=row["Category"],
                    placeholder="e.g., No Medical Claims",
                    key=f"cat_{uid}",
                )
                c3.markdown("<div style='height:28px;'></div>", unsafe_allow_html=True)
                if c3.button("🗑️", key=f"del_{uid}", help=f"Delete {row['Rule ID']}", use_container_width=True):
                    remaining = [r for i, r in enumerate(rule_rows) if i != idx]
                    RULES_FILE.write_text(serialize_rules_md(header_line, remaining), encoding="utf-8")
                    st.rerun()

                desc_val = st.text_area(
                    "Compliance Requirement",
                    value=row["Compliance Rule"],
                    height=72,
                    key=f"desc_{uid}",
                )
                updated_rows.append(
                    {
                        "Rule ID": rid_val,
                        "Category": cat_val,
                        "Compliance Rule": desc_val,
                    }
                )

        if save_top:
            RULES_FILE.write_text(serialize_rules_md(header_line, updated_rows), encoding="utf-8")
            st.success("Saved all rule updates to fmcg_claims_rules.md!")

        st.divider()
        st.markdown("#### ➕ Add a New Compliance Rule")
        with st.container(border=True):
            next_num = len(rule_rows) + 1
            with st.form("add_new_rule_box", clear_on_submit=True):
                ac1, ac2 = st.columns([1.1, 2.9])
                new_id = ac1.text_input("New Rule ID", value=f"RULE-{next_num:02d}")
                new_cat = ac2.text_input("Category", placeholder="e.g., Caffeine & Serving Disclosure")
                new_desc = st.text_area(
                    "Compliance Requirement",
                    placeholder="Write the exact rule the Critic agent must enforce...",
                    height=75,
                )
                if st.form_submit_button("➕ Add Rule to Rulebook", type="primary"):
                    if new_id.strip() and new_desc.strip():
                        updated_rows.append(
                            {
                                "Rule ID": new_id.strip().upper(),
                                "Category": new_cat.strip(),
                                "Compliance Rule": new_desc.strip(),
                            }
                        )
                        RULES_FILE.write_text(serialize_rules_md(header_line, updated_rows), encoding="utf-8")
                        st.success(f"Added {new_id.strip().upper()}!")
                        st.rerun()
                    else:
                        st.warning("Please enter both a Rule ID and a Compliance Requirement.")

        with st.expander("Preview Generated Markdown (FAISS Input)"):
            st.code(RULES_FILE.read_text(encoding="utf-8"), language="markdown")
    else:
        st.error(f"Rulebook not found at {RULES_FILE}")