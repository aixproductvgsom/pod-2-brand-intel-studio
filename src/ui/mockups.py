import base64
import os
import re

import streamlit as st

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