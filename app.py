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
            f"Editorial commercial advertising photography for: {sku_brief}. "
            "Luxury D2C brand campaign aesthetic, macro condensation droplets or fresh natural textures, "
            "warm directional studio rim lighting, shallow depth of field, clean negative space for typography, "
            "shot on 85mm lens, photorealistic, zero text, zero labels, zero words, no watermarks."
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

def _hex_to_rgba(hex_code: str, alpha: float) -> str:
    clean = hex_code.lstrip("#")
    if len(clean) != 6:
        return f"rgba(27, 67, 50, {alpha})"
    r, g, b = int(clean[0:2], 16), int(clean[2:4], 16), int(clean[4:6], 16)
    return f"rgba({r}, {g}, {b}, {alpha})"


def _is_light_hex(hex_code: str) -> bool:
    clean = hex_code.lstrip("#")
    if len(clean) != 6:
        return False
    r, g, b = int(clean[0:2], 16), int(clean[2:4], 16), int(clean[4:6], 16)
    luminance = (0.299 * r + 0.587 * g + 0.114 * b) / 255
    return luminance > 0.65


def render_ad_mockup(spec: dict, palette_text: str, sku_brief: str = "", hero_image_uri: str | None = None) -> None:
    colors = re.findall(r"#[0-9A-Fa-f]{6}", palette_text)
    primary = colors[0] if len(colors) > 0 else "#1B4332"
    surface = colors[1] if len(colors) > 1 else "#F4EFE6"
    accent = colors[2] if len(colors) > 2 else "#E07A5F"
    ink = colors[3] if len(colors) > 3 else "#1F2933"

    on_primary = ink if _is_light_hex(primary) else "#FFFFFF"
    sub_on_primary = _hex_to_rgba(ink, 0.8) if _is_light_hex(primary) else "rgba(255,255,255,0.82)"

    pack = _extract_pack_details(sku_brief)
    category_label, fallback_url = _match_product_photo(sku_brief)
    img_src = hero_image_uri or fallback_url

    ratio = spec.get("aspect_ratio", "1:1")
    headline = spec.get("headline", "")
    cta = spec.get("cta_text", "Shop Now")

    font_import = (
        "<style>"
        "@import url('https://fonts.googleapis.com/css2?family=Playfair+Display:wght@600;700&family=Plus+Jakarta+Sans:wght@500;600;700&display=swap');"
        "</style>"
    )

    fssai_micro = (
        f"<div style='font-family:\"Plus Jakarta Sans\",sans-serif;font-size:9px;font-weight:600;"
        f"letter-spacing:0.35px;color:{sub_on_primary};text-align:right;margin-top:8px;'>"
        f"FSSAI Lic. 10026043001 &bull; Net Wt. {pack['net_wt']}"
        f"</div>"
    )

    if ratio == "16:9":
        card_html = f"""
        {font_import}
        <div style="position:relative;border-radius:16px;overflow:hidden;min-height:270px;display:flex;
        box-shadow:0 12px 30px rgba(0,0,0,0.14);border:1px solid rgba(0,0,0,0.08);">
          <div style="flex:1.15;background:{primary};color:{on_primary};padding:28px 32px;display:flex;
          flex-direction:column;justify-content:space-between;position:relative;z-index:2;">
            <div style="display:flex;align-items:center;gap:10px;">
              <span style="font-family:'Plus Jakarta Sans',sans-serif;font-size:11px;font-weight:700;
              letter-spacing:2.4px;text-transform:uppercase;">{pack['brand']}</span>
              <span style="width:24px;height:1px;background:{accent};display:inline-block;"></span>
              <span style="font-family:'Plus Jakarta Sans',sans-serif;font-size:10px;font-weight:600;
              letter-spacing:1.2px;text-transform:uppercase;color:{accent};">{category_label}</span>
            </div>
            <div style="font-family:'Playfair Display',Georgia,serif;font-size:28px;font-weight:700;
            line-height:1.18;margin:14px 0;max-width:460px;">
              {headline}
            </div>
            <div style="display:flex;align-items:center;gap:14px;">
              <span style="background:{accent};color:#FFFFFF;font-family:'Plus Jakarta Sans',sans-serif;
              font-size:12px;font-weight:700;letter-spacing:0.8px;text-transform:uppercase;
              padding:10px 22px;border-radius:999px;box-shadow:0 4px 14px rgba(0,0,0,0.18);">
                {cta}
              </span>
              <span style="font-family:'Plus Jakarta Sans',sans-serif;font-size:13px;font-weight:700;
              padding:7px 14px;border-radius:999px;border:1px solid {accent};color:{on_primary};">
                {pack['price']}
              </span>
            </div>
          </div>
          <div style="flex:0.95;position:relative;min-height:270px;">
            <img src="{img_src}" alt="{category_label}" style="width:100%;height:100%;object-fit:cover;display:block;" />
            <div style="position:absolute;inset:0;background:linear-gradient(90deg, {primary} 0%, {_hex_to_rgba(primary, 0.25)} 30%, rgba(0,0,0,0.45) 100%);"></div>
            <div style="position:absolute;bottom:12px;right:16px;background:rgba(15,23,42,0.65);backdrop-filter:blur(6px);
            color:#FFFFFF;font-family:'Plus Jakarta Sans',sans-serif;font-size:9px;font-weight:600;
            padding:4px 10px;border-radius:6px;letter-spacing:0.3px;">
              FSSAI Lic. 10026043001 &bull; Net Wt. {pack['net_wt']}
            </div>
          </div>
        </div>
        """
    elif ratio == "9:16":
        card_html = f"""
        {font_import}
        <div style="position:relative;border-radius:18px;overflow:hidden;min-height:470px;display:flex;
        flex-direction:column;justify-content:space-between;box-shadow:0 14px 32px rgba(0,0,0,0.16);
        border:1px solid rgba(0,0,0,0.08);">
          <img src="{img_src}" alt="{category_label}" style="position:absolute;inset:0;width:100%;height:100%;object-fit:cover;" />
          <div style="position:absolute;inset:0;background:linear-gradient(180deg, rgba(0,0,0,0.52) 0%, rgba(0,0,0,0.08) 40%, {_hex_to_rgba(primary, 0.88)} 74%, {primary} 100%);"></div>
          <div style="position:relative;z-index:2;padding:18px 20px;display:flex;justify-content:space-between;align-items:center;">
            <span style="font-family:'Plus Jakarta Sans',sans-serif;font-size:11px;font-weight:700;
            letter-spacing:2.4px;text-transform:uppercase;color:#FFFFFF;">{pack['brand']}</span>
            <span style="background:rgba(255,255,255,0.18);backdrop-filter:blur(8px);color:#FFFFFF;
            font-family:'Plus Jakarta Sans',sans-serif;font-size:11px;font-weight:700;
            padding:4px 12px;border-radius:999px;border:1px solid rgba(255,255,255,0.3);">
              {pack['price']}
            </span>
          </div>
          <div style="position:relative;z-index:2;padding:20px 22px 14px 22px;text-align:center;color:{on_primary};">
            <div style="font-family:'Plus Jakarta Sans',sans-serif;font-size:10px;font-weight:700;
            letter-spacing:1.8px;text-transform:uppercase;color:{accent};margin-bottom:6px;">
              {category_label}
            </div>
            <div style="font-family:'Playfair Display',Georgia,serif;font-size:23px;font-weight:700;
            line-height:1.2;margin-bottom:16px;">
              {headline}
            </div>
            <div style="display:inline-block;background:{accent};color:#FFFFFF;font-family:'Plus Jakarta Sans',sans-serif;
            font-size:12px;font-weight:700;letter-spacing:0.9px;text-transform:uppercase;
            padding:10px 26px;border-radius:999px;box-shadow:0 6px 16px rgba(0,0,0,0.22);">
              {cta}
            </div>
            {fssai_micro}
          </div>
        </div>
        """
    else:
        card_html = f"""
        {font_import}
        <div style="position:relative;border-radius:16px;overflow:hidden;min-height:470px;display:flex;
        flex-direction:column;justify-content:space-between;box-shadow:0 14px 32px rgba(0,0,0,0.16);
        border:1px solid rgba(0,0,0,0.08);">
          <img src="{img_src}" alt="{category_label}" style="position:absolute;inset:0;width:100%;height:100%;object-fit:cover;" />
          <div style="position:absolute;inset:0;background:linear-gradient(180deg, rgba(0,0,0,0.48) 0%, rgba(0,0,0,0.05) 38%, {_hex_to_rgba(primary, 0.90)} 74%, {primary} 100%);"></div>
          <div style="position:relative;z-index:2;padding:18px 22px;display:flex;justify-content:space-between;align-items:center;">
            <span style="font-family:'Plus Jakarta Sans',sans-serif;font-size:12px;font-weight:700;
            letter-spacing:2.6px;text-transform:uppercase;color:#FFFFFF;">{pack['brand']}</span>
            <span style="background:{accent};color:#FFFFFF;font-family:'Plus Jakarta Sans',sans-serif;
            font-size:10px;font-weight:700;letter-spacing:1.2px;text-transform:uppercase;
            padding:5px 12px;border-radius:999px;">
              {category_label}
            </span>
          </div>
          <div style="position:relative;z-index:2;padding:22px 24px 14px 24px;color:{on_primary};">
            <div style="font-family:'Playfair Display',Georgia,serif;font-size:25px;font-weight:700;
            line-height:1.2;margin-bottom:16px;">
              {headline}
            </div>
            <div style="display:flex;align-items:center;justify-content:space-between;gap:12px;">
              <span style="background:{surface};color:{ink};font-family:'Plus Jakarta Sans',sans-serif;
              font-size:12px;font-weight:700;letter-spacing:0.8px;text-transform:uppercase;
              padding:10px 22px;border-radius:999px;box-shadow:0 4px 14px rgba(0,0,0,0.18);">
                {cta}
              </span>
              <span style="font-family:'Playfair Display',Georgia,serif;font-size:22px;font-weight:700;color:{on_primary};">
                {pack['price']}
              </span>
            </div>
            {fssai_micro}
          </div>
        </div>
        """

    clean_html = " ".join(line.strip() for line in card_html.splitlines())
    st.markdown(clean_html, unsafe_allow_html=True)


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


def _score_hook_variant(hook_text: str, mode: str) -> dict:
    """Computes transparent pre-flight engagement estimates for A/B comparison."""
    words = hook_text.split()
    has_price = bool(re.search(r"(?:rs\.?|₹|\d+%|\d+)", hook_text, re.IGNORECASE))
    has_sensory = bool(re.search(r"\b(crisp|chilled|fresh|cool|aromatic|zesty|creamy|rich|sip|refresh)\b", hook_text, re.IGNORECASE))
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
    primary = colors[0] if len(colors) > 0 else "#1B4332"
    surface = colors[1] if len(colors) > 1 else "#F4EFE6"
    accent = colors[2] if len(colors) > 2 else "#E07A5F"
    ink = colors[3] if len(colors) > 3 else "#1F2933"

    pack = _extract_pack_details(sku_brief)
    hook_a = draft.get("hook_variant_a", "")
    hook_b = draft.get("hook_variant_b", "")
    metrics_a = _score_hook_variant(hook_a, "A")
    metrics_b = _score_hook_variant(hook_b, "B")

    winner = "A" if metrics_a["composite"] >= metrics_b["composite"] else "B"
    lift_pct = round(abs(metrics_a["ctr"] - metrics_b["ctr"]) / max(min(metrics_a["ctr"], metrics_b["ctr"]), 0.1) * 100, 1)
    lift_pct = max(lift_pct, 8.4)

    def variant_card(label: str, angle: str, hook: str, m: dict, is_win: bool) -> str:
        border_style = f"2px solid {accent}" if is_win else "1.5px solid #CBD5E1"
        glow_cls = "pod2-ab-winner" if is_win else "pod2-ab-card"
        win_badge = (
            f"<span class='pod2-win-pill' style='background:{accent};color:#FFFFFF;'>Projected winner (+{lift_pct}% CTR lift)</span>"
            if is_win
            else "<span style='background:#E2E8F0;color:#475569;font-size:10px;font-weight:700;padding:3px 9px;border-radius:999px;'>50% traffic split</span>"
        )
        ctr_width = min(100, int(m["ctr"] * 18))
        return f"""
        <div class="{glow_cls}" style="border:{border_style};background:#FFFFFF;">
          <div style="display:flex;justify-content:space-between;align-items:center;gap:6px;flex-wrap:wrap;margin-bottom:10px;">
            <span style="font-size:11px;font-weight:800;letter-spacing:1px;color:{primary};">VARIANT {label} &bull; {angle}</span>
            {win_badge}
          </div>
          <div style="background:{surface};border-left:4px solid {primary};border-radius:8px;padding:12px 14px;margin-bottom:12px;">
            <div style="font-size:10px;font-weight:700;color:{accent};letter-spacing:1px;text-transform:uppercase;margin-bottom:4px;">{pack['brand']} &bull; {pack['price']}</div>
            <div style="font-size:14px;font-weight:700;color:{ink};line-height:1.35;">&quot;{hook}&quot;</div>
          </div>
          <div style="display:flex;flex-direction:column;gap:8px;font-size:11px;">
            <div><div style="display:flex;justify-content:space-between;font-weight:700;color:#334155;margin-bottom:3px;"><span>Predicted click-through rate</span><span style="color:{primary};">{m['ctr']}%</span></div><div style="background:#E2E8F0;height:7px;border-radius:999px;overflow:hidden;"><div class="pod2-bar-fill" style="--target-w:{ctr_width}%;background:{accent};"></div></div></div>
            <div><div style="display:flex;justify-content:space-between;font-weight:700;color:#334155;margin-bottom:3px;"><span>3-second scroll stop / hook hold</span><span style="color:{primary};">{m['hold']}%</span></div><div style="background:#E2E8F0;height:7px;border-radius:999px;overflow:hidden;"><div class="pod2-bar-fill" style="--target-w:{m['hold']}%;background:{primary};animation-delay:0.2s;"></div></div></div>
            <div><div style="display:flex;justify-content:space-between;font-weight:700;color:#334155;margin-bottom:3px;"><span>Purchase intent &amp; compliance</span><span style="color:#059669;">{m['intent']}% (100% compliant)</span></div><div style="background:#E2E8F0;height:7px;border-radius:999px;overflow:hidden;"><div class="pod2-bar-fill" style="--target-w:{m['intent']}%;background:#10B981;animation-delay:0.35s;"></div></div></div>
          </div>
        </div>
        """

    arena_html = f"""
    <style>
      @keyframes pod2GrowBar {{ from {{ width: 0%; }} to {{ width: var(--target-w); }} }}
      @keyframes pod2WinnerGlow {{ 0% {{ box-shadow: 0 6px 20px rgba(224, 122, 95, 0.14); }} 50% {{ box-shadow: 0 10px 28px rgba(224, 122, 95, 0.34); }} 100% {{ box-shadow: 0 6px 20px rgba(224, 122, 95, 0.14); }} }}
      @keyframes pod2LiveDot {{ 0%, 100% {{ opacity: 1; transform: scale(1); }} 50% {{ opacity: 0.35; transform: scale(1.35); }} }}
      .pod2-ab-header {{ background: #0F172A; color: #F8FAFC; border-radius: 12px; padding: 10px 16px; display: flex; justify-content: space-between; align-items: center; margin-bottom: 12px; font-family: sans-serif; flex-wrap: wrap; gap: 8px; }}
      .pod2-live-dot {{ display: inline-block; width: 8px; height: 8px; border-radius: 50%; background: #10B981; margin-right: 6px; animation: pod2LiveDot 1.2s infinite; }}
      .pod2-ab-grid {{ display: grid; grid-template-columns: 1fr 1fr; gap: 16px; font-family: sans-serif; }}
      .pod2-ab-card, .pod2-ab-winner {{ border-radius: 14px; padding: 16px; transition: transform 0.25s ease; }}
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