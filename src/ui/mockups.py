import base64
import os
import re

import streamlit as st

CATEGORY_PHOTO_LIBRARY = [
    (
        {"face serum", "serum", "niacinamide", "vitamin c", "retinol", "hyaluronic", "moisturizer", "sunscreen", "spf", "skincare", "face wash", "cleanser", "toner", "under eye", "skin"},
        "Skincare & Clinical Serums",
        "https://images.unsplash.com/photo-1620916566398-39f1143ab7be?auto=format&fit=crop&w=800&q=80",
    ),
    (
        {"shampoo", "conditioner", "hair oil", "hair serum", "hair mask", "haircare", "scalp", "anti-dandruff", "keratin", "bhringraj", "amla"},
        "Haircare & Botanical Oils",
        "https://images.unsplash.com/photo-1608248597279-f99d160bfcbc?auto=format&fit=crop&w=800&q=80",
    ),
    (
        {"body wash", "body lotion", "shower gel", "soap", "hand wash", "body scrub", "lip balm", "body butter", "deodorant", "perfume", "fragrance"},
        "Bath & Body Care",
        "https://images.unsplash.com/photo-1556228578-0d85b1a4d571?auto=format&fit=crop&w=800&q=80",
    ),
    (
        {"iced tea", "herbal tea", "green tea", "matcha", "tulsi", "ginger", "chamomile", "peach tea", "lemon tea", "kombucha", "tea"},
        "Herbal & Sparkling Iced Tea",
        "https://images.unsplash.com/photo-1556679343-c7306c1976bc?auto=format&fit=crop&w=800&q=80",
    ),
    (
        {"masala chai", "chai", "assam tea", "darjeeling tea", "elaichi", "tea leaves", "kadak", "ctc", "hot tea", "tea bags"},
        "Estate Chai & Loose-Leaf Tea",
        "https://images.unsplash.com/photo-1544787219-7f47ccb76574?auto=format&fit=crop&w=800&q=80",
    ),
    (
        {"cold brew", "iced coffee", "iced latte", "frappe", "chilled coffee", "rtd coffee", "coffee can"},
        "Cold Brew & RTD Coffee",
        "https://images.unsplash.com/photo-1461023058943-07fcbe16d735?auto=format&fit=crop&w=800&q=80",
    ),
    (
        {"filter coffee", "roast coffee", "arabica", "robusta", "espresso", "cappuccino", "latte", "instant coffee", "coffee powder", "coffee beans", "chikmagalur", "coorg", "coffee"},
        "Artisanal Roast & Filter Coffee",
        "https://images.unsplash.com/photo-1509042239860-f550ce710b93?auto=format&fit=crop&w=800&q=80",
    ),
    (
        {"mango", "alphonso", "orange juice", "fruit juice", "juice", "guava", "pomegranate", "lychee", "nectar", "coconut water", "tender coconut", "aam panna"},
        "Chilled Fruit Beverage",
        "https://images.unsplash.com/photo-1546173159-315724a31696?auto=format&fit=crop&w=800&q=80",
    ),
    (
        {"soda", "cola", "sparkling water", "tonic", "ginger ale", "lemonade", "nimbu", "lime", "cooler", "citrus", "orange", "lemon", "electrolyte", "energy drink", "mocktail"},
        "Sparkling Cooler & Mixer",
        "https://images.unsplash.com/photo-1513558161293-cdaf765ed2fd?auto=format&fit=crop&w=800&q=80",
    ),
    (
        {"protein shake", "whey", "plant protein", "smoothie", "milkshake", "health drink", "malt", "collagen", "nutrition"},
        "Protein & Functional Nutrition",
        "https://images.unsplash.com/photo-1553530666-ba11a7da3888?auto=format&fit=crop&w=800&q=80",
    ),
    (
        {"paneer", "malai paneer", "malai", "ghee", "cow ghee", "butter", "cheese", "cheddar", "mozzarella"},
        "Fresh Indian Dairy & Paneer",
        "https://images.unsplash.com/photo-1631452180519-c014fe946bc7?auto=format&fit=crop&w=800&q=80",
    ),
    (
        {"milk", "curd", "dahi", "yogurt", "greek yogurt", "lassi", "buttermilk", "chaas", "probiotic", "oat milk", "almond milk", "dairy"},
        "Fresh Milk & Probiotic Dairy",
        "https://images.unsplash.com/photo-1550583724-b2692b85b150?auto=format&fit=crop&w=800&q=80",
    ),
    (
        {"dosa", "idli", "vada", "uttapam", "sambar", "chutney", "idli dosa batter", "batter", "upma", "pongal", "rasam", "curd rice", "udupi", "chettinad"},
        "Authentic South Indian Kitchen",
        "https://images.unsplash.com/photo-1589301760014-d929f3979dbc?auto=format&fit=crop&w=800&q=80",
    ),
    (
        {"biryani", "curry", "dal makhani", "rajma", "chole", "ready to eat", "ready-to-eat", "meal bowl", "khichdi", "paratha", "pulao"},
        "Gourmet Ready-to-Eat Meal",
        "https://images.unsplash.com/photo-1585937421612-70a008356fbe?auto=format&fit=crop&w=800&q=80",
    ),
    (
        {"masala", "turmeric", "haldi", "chilli", "cumin", "jeera", "garam masala", "spices", "black pepper", "cardamom", "saffron", "pickle", "achar"},
        "Pure Spices & Culinary Masalas",
        "https://images.unsplash.com/photo-1596040033229-a9821ebd058d?auto=format&fit=crop&w=800&q=80",
    ),
    (
        {"banana chips", "potato chips", "chips", "makhana", "namkeen", "bhujia", "murukku", "nachos", "popcorn", "crisps", "peri-peri", "kurkure", "snack"},
        "Crispy Snacks & Namkeen",
        "https://images.unsplash.com/photo-1599490659213-e2b9527bd087?auto=format&fit=crop&w=800&q=80",
    ),
    (
        {"almonds", "almond", "cashews", "cashew", "pistachios", "walnuts", "raisins", "dry fruits", "trail mix", "dates", "peanuts", "chia", "seeds"},
        "Roasted Nuts & Superfood Mix",
        "https://images.unsplash.com/photo-1508061253366-f7da158b6d46?auto=format&fit=crop&w=800&q=80",
    ),
    (
        {"oats", "rolled oats", "muesli", "granola", "cornflakes", "cereal", "ragi", "millet", "millets", "jowar", "porridge"},
        "Wholegrain Breakfast & Millets",
        "https://images.unsplash.com/photo-1517673132405-a56a62b18caf?auto=format&fit=crop&w=800&q=80",
    ),
    (
        {"cookie", "cookies", "biscuit", "biscuits", "digestive", "wafer", "cracker", "shortbread", "nankhatai"},
        "Artisanal Cookies & Biscuits",
        "https://images.unsplash.com/photo-1499636136210-6f4ee915583e?auto=format&fit=crop&w=800&q=80",
    ),
    (
        {"bakery", "cake", "brownie", "muffin", "croissant", "bread", "sourdough", "rusk", "pastry"},
        "Craft Bakery & Patisserie",
        "https://images.unsplash.com/photo-1509440159596-0249088772ff?auto=format&fit=crop&w=800&q=80",
    ),
    (
        {"chocolate", "dark chocolate", "cocoa", "cacao", "truffle", "praline", "fudge", "sweet", "mithai", "laddu", "barfi"},
        "Artisanal Chocolate & Confectionery",
        "https://images.unsplash.com/photo-1511381939415-e44015466834?auto=format&fit=crop&w=800&q=80",
    ),
    (
        {"noodles", "instant noodles", "ramen", "hakka", "pasta", "macaroni", "vermicelli"},
        "Instant Noodles & Gourmet Pasta",
        "https://images.unsplash.com/photo-1569718212165-3a8278d5f624?auto=format&fit=crop&w=800&q=80",
    ),
    (
        {"honey", "peanut butter", "almond butter", "jam", "marmalade", "chocolate spread", "hazelnut spread", "chyawanprash"},
        "Organic Honey & Artisanal Spreads",
        "https://images.unsplash.com/photo-1587049352847-4a222e784d38?auto=format&fit=crop&w=800&q=80",
    ),
    (
        {"ice cream", "gelato", "sorbet", "kulfi", "popsicle", "sundae", "frozen dessert"},
        "Artisanal Ice Cream & Frozen Treats",
        "https://images.unsplash.com/photo-1497034825429-c343d7c6a68f?auto=format&fit=crop&w=800&q=80",
    ),
]
DEFAULT_PRODUCT_PHOTOS = {
    "1:1": "https://images.unsplash.com/photo-1542838132-92c53300491e?auto=format&fit=crop&w=900&q=80",
    "9:16": "https://images.unsplash.com/photo-1508061253366-f7da158b6d46?auto=format&fit=crop&w=700&q=80",
    "16:9": "https://images.unsplash.com/photo-1596040033229-a9821ebd058d?auto=format&fit=crop&w=1100&q=80",
}

CATEGORY_PHOTO_LIBRARY = [
    ({"makhana", "fox nut", "fox nuts", "lotus seed", "puffed", "popcorn", "roasted makhana"}, "Oven-Roasted Makhana", {"1:1":"https://images.unsplash.com/photo-1578849278619-e73505e9610f?auto=format&fit=crop&w=900&q=80", "9:16":"https://images.unsplash.com/photo-1505686994434-e3cc5abf1330?auto=format&fit=crop&w=700&q=80", "16:9":"https://images.unsplash.com/photo-1596040033229-a9821ebd058d?auto=format&fit=crop&w=1100&q=80"}),
    ({"face serum", "serum", "niacinamide", "vitamin c", "retinol", "hyaluronic", "moisturizer", "sunscreen", "spf", "skincare", "face wash", "cleanser", "toner"}, "Clinical Skincare Serum", {"1:1":"https://images.unsplash.com/photo-1620916566398-39f1143ab7be?auto=format&fit=crop&w=900&q=80", "9:16":"https://images.unsplash.com/photo-1556228578-0d85b1a4d571?auto=format&fit=crop&w=700&q=80", "16:9":"https://images.unsplash.com/photo-1608248597279-f99d160bfcbc?auto=format&fit=crop&w=1100&q=80"}),
    ({"shampoo", "conditioner", "hair oil", "hair serum", "haircare", "body wash", "body lotion", "soap", "perfume", "fragrance"}, "Botanical Personal Care", {"1:1":"https://images.unsplash.com/photo-1608248597279-f99d160bfcbc?auto=format&fit=crop&w=900&q=80", "9:16":"https://images.unsplash.com/photo-1556228578-0d85b1a4d571?auto=format&fit=crop&w=700&q=80", "16:9":"https://images.unsplash.com/photo-1620916566398-39f1143ab7be?auto=format&fit=crop&w=1100&q=80"}),
    ({"iced tea", "sparkling iced tea", "herbal tea", "green tea", "matcha", "tulsi", "ginger", "chamomile", "kombucha", "tea"}, "Botanical Iced Tea", {"1:1":"https://images.unsplash.com/photo-1556679343-c7306c1976bc?auto=format&fit=crop&w=900&q=80", "9:16":"https://images.unsplash.com/photo-1513558161293-cdaf765ed2fd?auto=format&fit=crop&w=700&q=80", "16:9":"https://images.unsplash.com/photo-1544787219-7f47ccb76574?auto=format&fit=crop&w=1100&q=80"}),
    ({"masala chai", "chai", "assam tea", "darjeeling", "elaichi", "kadak"}, "Estate Masala Chai", {"1:1":"https://images.unsplash.com/photo-1544787219-7f47ccb76574?auto=format&fit=crop&w=900&q=80", "9:16":"https://images.unsplash.com/photo-1556679343-c7306c1976bc?auto=format&fit=crop&w=700&q=80", "16:9":"https://images.unsplash.com/photo-1596040033229-a9821ebd058d?auto=format&fit=crop&w=1100&q=80"}),
    ({"cold brew", "hazelnut cold brew", "iced coffee", "iced latte", "frappe", "coffee", "espresso", "arabica", "chikmagalur", "filter coffee"}, "Craft Cold Brew Coffee", {"1:1":"https://images.unsplash.com/photo-1461023058943-07fcbe16d735?auto=format&fit=crop&w=900&q=80", "9:16":"https://images.unsplash.com/photo-1511920170033-f8396924c348?auto=format&fit=crop&w=700&q=80", "16:9":"https://images.unsplash.com/photo-1509042239860-f550ce710b93?auto=format&fit=crop&w=1100&q=80"}),
    ({"paneer", "malai paneer", "curd", "dairy", "milk", "dahi", "yogurt", "ghee", "butter", "cheese", "lassi"}, "Fresh Farm Dairy", {"1:1":"https://images.unsplash.com/photo-1631452180519-c014fe946bc7?auto=format&fit=crop&w=900&q=80", "9:16":"https://images.unsplash.com/photo-1550583724-b2692b85b150?auto=format&fit=crop&w=700&q=80", "16:9":"https://images.unsplash.com/photo-1585937421612-70a008356fbe?auto=format&fit=crop&w=1100&q=80"}),
    ({"mango", "alphonso", "citrus", "orange", "juice", "cooler", "lemon", "lemonade", "soda", "cola", "coconut water"}, "Chilled Fruit Cooler", {"1:1":"https://images.unsplash.com/photo-1546173159-315724a31696?auto=format&fit=crop&w=900&q=80", "9:16":"https://images.unsplash.com/photo-1513558161293-cdaf765ed2fd?auto=format&fit=crop&w=700&q=80", "16:9":"https://images.unsplash.com/photo-1553530666-ba11a7da3888?auto=format&fit=crop&w=1100&q=80"}),
    ({"dosa", "idli", "vada", "sambar", "chutney", "batter", "curd rice", "udupi", "biryani", "curry", "meal bowl"}, "Authentic Indian Kitchen", {"1:1":"https://images.unsplash.com/photo-1589301760014-d929f3979dbc?auto=format&fit=crop&w=900&q=80", "9:16":"https://images.unsplash.com/photo-1585937421612-70a008356fbe?auto=format&fit=crop&w=700&q=80", "16:9":"https://images.unsplash.com/photo-1596040033229-a9821ebd058d?auto=format&fit=crop&w=1100&q=80"}),
    ({"banana chips", "potato chips", "chips", "namkeen", "bhujia", "murukku", "nachos", "crisps", "snack"}, "Artisanal Crispy Chips", {"1:1":"https://images.unsplash.com/photo-1599490659213-e2b9527bd087?auto=format&fit=crop&w=900&q=80", "9:16":"https://images.unsplash.com/photo-1508061253366-f7da158b6d46?auto=format&fit=crop&w=700&q=80", "16:9":"https://images.unsplash.com/photo-1596040033229-a9821ebd058d?auto=format&fit=crop&w=1100&q=80"}),
    ({"oats", "muesli", "granola", "millet", "ragi", "almonds", "cashews", "trail mix", "dry fruits", "protein"}, "Superfood & Wholegrain Mix", {"1:1":"https://images.unsplash.com/photo-1517673132405-a56a62b18caf?auto=format&fit=crop&w=900&q=80", "9:16":"https://images.unsplash.com/photo-1508061253366-f7da158b6d46?auto=format&fit=crop&w=700&q=80", "16:9":"https://images.unsplash.com/photo-1553530666-ba11a7da3888?auto=format&fit=crop&w=1100&q=80"}),
    ({"cookie", "cookies", "biscuit", "bakery", "cake", "chocolate", "cocoa", "sweet", "mithai", "honey", "ice cream"}, "Craft Bakery & Confectionery", {"1:1":"https://images.unsplash.com/photo-1499636136210-6f4ee915583e?auto=format&fit=crop&w=900&q=80", "9:16":"https://images.unsplash.com/photo-1511381939415-e44015466834?auto=format&fit=crop&w=700&q=80", "16:9":"https://images.unsplash.com/photo-1509440159596-0249088772ff?auto=format&fit=crop&w=1100&q=80"}),
]

BENEFIT_CUE_PATTERNS = [
    (r"\boven[- ]roasted\b", "OVEN-ROASTED"),
    (r"\bperi[- ]peri\b", "PERI-PERI SPICE"),
    (r"\blow[- ]sugar\b", "LOW SUGAR"),
    (r"\bcold brew\b", "COLD BREW"),
    (r"\barabica\b", "100% ARABICA"),
    (r"\bniacinamide\b", "NIACINAMIDE"),
    (r"\brice water\b", "RICE WATER"),
    (r"\btulsi[- ]ginger\b", "TULSI & GINGER"),
    (r"\bmalai\b", "FRESH MALAI"),
    (r"\bprobiotic\b", "PROBIOTIC"),
]


def render_palette_swatches(palette_text: str) -> None:
    hex_codes = re.findall(r"#[0-9A-Fa-f]{6}", palette_text)
    if not hex_codes:
        return
    cols = st.columns(len(hex_codes))
    for col, code in zip(cols, hex_codes):
        col.markdown(
            f"<div style='background:{code};height:30px;border-radius:8px;border:1px solid rgba(189,159,103,0.55);box-shadow:0 4px 12px rgba(0,0,0,0.35);'></div>"
            f"<div style='text-align:center;font-size:11px;margin-top:5px;color:#E2E8F0;font-family:\"JetBrains Mono\",monospace;letter-spacing:0.5px;'>{code.upper()}</div>",
            unsafe_allow_html=True,
        )


def _match_product_photo(sku_brief: str, aspect_ratio: str = "1:1") -> tuple[str, str]:
    """Scores SKU title keywords first and returns a ratio-specific fallback photo."""
    brief_lower = sku_brief.lower()
    quoted_match = re.search(r"['\"]([^'\"]+)['\"]", brief_lower)
    title_text = quoted_match.group(1) if quoted_match else brief_lower[:95]

    best_score = 0
    best_label = "FMCG Consumer Launch"
    best_urls = DEFAULT_PRODUCT_PHOTOS

    for keywords, label, urls_by_ratio in CATEGORY_PHOTO_LIBRARY:
        score = 0
        for kw in keywords:
            pattern = r"\b" + re.escape(kw.lower()) + r"\b"
            if re.search(pattern, title_text):
                score += 8 if " " in kw else 4
            elif re.search(pattern, brief_lower):
                score += 3 if " " in kw else 1

        if score > best_score:
            best_score = score
            best_label = label
            best_urls = urls_by_ratio

    chosen_url = best_urls.get(aspect_ratio) or best_urls.get("1:1") or DEFAULT_PRODUCT_PHOTOS["1:1"]
    return best_label, chosen_url


def _discover_image_models(client) -> list[str]:
    """Prioritize Nano Banana 3 / 2.1 and Gemini Image models active on the API key."""
    preferred = [
        "gemini-nano-banana-3",
        "gemini-nano-banana-2.1",
        "gemini-2.5-flash-image",
        "imagen-3.0-fast-generate-001",
    ]
    discovered = []
    try:
        for model in client.models.list():
            name = (getattr(model, "name", "") or "").replace("models/", "")
            low = name.lower()
            if any(skip in low for skip in ("embedding", "veo", "video", "tts", "audio")):
                continue
            if "banana" in low or "image" in low or "imagen" in low:
                discovered.append(name)
    except Exception:
        pass

    active_set = set(discovered)
    ordered = [model_name for model_name in preferred if not active_set or model_name in active_set]
    for model_name in sorted(discovered):
        if model_name not in ordered:
            ordered.append(model_name)
    return ordered or preferred


@st.cache_data(show_spinner=False, max_entries=24)
def generate_ai_hero_image(
    sku_brief: str,
    palette_text: str = "",
    custom_direction: str = "",
    aspect_hint: str = "1:1",
) -> str | None:
    """Generates bespoke SKU product photography matched to brief, palette, and ratio."""
    api_key = os.getenv("GOOGLE_API_KEY") or os.getenv("GEMINI_API_KEY")
    if not api_key:
        return None

    framing_map = {
        "1:1": "Square 1:1 hero composition with the product centered-right and negative space bottom-left.",
        "9:16": "Vertical 9:16 story composition with dynamic ingredient motion and dark negative space.",
        "16:9": "Wide 16:9 tabletop commercial composition with the hero product arranged on the right.",
    }
    palette_note = f"Palette: {palette_text}." if palette_text else ""
    extra_note = f"Additional art direction: {custom_direction}." if custom_direction.strip() else ""
    prompt = (
        f"World-class D2C commercial product photography for: {sku_brief}. "
        f"{framing_map.get(aspect_hint, framing_map['1:1'])} {palette_note} {extra_note} "
        "Photorealistic macro textures, dramatic warm rim lighting, shallow depth of field, 85mm lens. "
        "Strictly NO text, NO printed words, NO letters, NO logos, NO watermarks."
    )

    try:
        from google import genai
        from google.genai import types

        client = genai.Client(api_key=api_key)
        for model_name in _discover_image_models(client):
            low = model_name.lower()
            try:
                if "imagen" in low:
                    response = client.models.generate_images(
                        model=model_name,
                        prompt=prompt,
                        config=types.GenerateImagesConfig(number_of_images=1, output_mime_type="image/jpeg"),
                    )
                    for item in getattr(response, "generated_images", []) or []:
                        raw = getattr(getattr(item, "image", None), "image_bytes", None)
                        if raw:
                            if isinstance(raw, str):
                                return raw
                            return f"data:image/jpeg;base64,{base64.b64encode(raw).decode('utf-8')}"
                else:
                    for modalities in (["TEXT", "IMAGE"], ["IMAGE"]):
                        try:
                            response = client.models.generate_content(
                                model=model_name,
                                contents=prompt,
                                config=types.GenerateContentConfig(response_modalities=modalities),
                            )
                            for candidate in getattr(response, "candidates", []) or []:
                                content = getattr(candidate, "content", None)
                                for part in getattr(content, "parts", []) or []:
                                    inline = getattr(part, "inline_data", None)
                                    if inline and getattr(inline, "data", None):
                                        mime = getattr(inline, "mime_type", "image/png") or "image/png"
                                        data = inline.data
                                        if isinstance(data, str):
                                            return data
                                        return f"data:{mime};base64,{base64.b64encode(data).decode('utf-8')}"
                        except Exception:
                            continue
            except Exception:
                continue
    except Exception:
        return None
    return None


def generate_ai_hero_suite(
    sku_brief: str,
    palette_text: str = "",
    custom_direction: str = "",
    multi_angle: bool = False,
) -> dict[str, str]:
    """Returns AI product photography keyed by aspect ratio."""
    ratios = ("1:1", "9:16", "16:9") if multi_angle else ("1:1",)
    out = {}
    for ratio in ratios:
        uri = generate_ai_hero_image(sku_brief, palette_text, custom_direction, ratio)
        if uri:
            out[ratio] = uri
    if out and not multi_angle:
        single = next(iter(out.values()))
        return {"1:1": single, "9:16": single, "16:9": single}
    return out


def _extract_pack_details(sku_brief: str) -> dict:
    price_match = re.search(r"(?:Rs\.?|₹)\s*(\d+(?:/\w+)?)", sku_brief, re.IGNORECASE)
    price_tag = f"₹{price_match.group(1)}" if price_match else "₹40"

    paren_pack = re.search(
        r"\(([^)]*(?:\d+\s*(?:ml|l|g|kg)|can|pouch|bottle|pack|jar|tub|box)[^)]*)\)",
        sku_brief,
        re.IGNORECASE,
    )
    pack_format = paren_pack.group(1).strip() if paren_pack else ""

    unit_match = re.search(r"\b(\d+\s*(?:ml|l|g|kg))\b", sku_brief, re.IGNORECASE)
    if unit_match:
        net_wt = unit_match.group(1).replace(" ", "")
    elif "/kg" in sku_brief.lower():
        net_wt = "1 kg"
    else:
        net_wt = "Standard Pack"

    if not pack_format:
        pack_format = net_wt

    action_stopwords = {
        "drive", "new", "category", "trial", "launch", "campaign", "for", "promote",
        "scale", "boost", "introduce", "build", "create", "execute", "run", "the",
        "a", "an", "with", "on", "in", "at", "high-margin", "geo-target", "position",
        "highlight", "address", "focus", "deliver", "capture", "target", "urban",
    }

    quoted = re.search(r"['\"]([^'\"]+)['\"]", sku_brief)
    known_brand = re.search(
        r"\b(ZestLeaf|CrunchCraft|GauAmrit|Malnad Roast|AuraSkin|NammaKitchen)\b\s*([A-Za-z0-9\-\s]{0,36})",
        sku_brief,
        re.IGNORECASE,
    )
    before_launch = re.search(r"^(.*?)\s+Launch Campaign", sku_brief, re.IGNORECASE)

    brand_label = "BRAND"
    variant_label = "Signature Edition"

    if quoted:
        clean_title = re.sub(r"\([^)]*\)", "", quoted.group(1)).strip()
        words = clean_title.split()
        if len(words) >= 3 and words[1].lower() in {"roast", "foods", "farms", "dairy", "naturals", "kitchen", "brew"}:
            brand_label = " ".join(words[:2]).upper()
            variant_label = " ".join(words[2:]) or "Signature Edition"
        elif words:
            brand_label = words[0].upper()
            variant_label = " ".join(words[1:]) or "Signature Edition"
    elif known_brand:
        brand_label = known_brand.group(1).upper()
        raw_var = re.split(
            r"\b(?:at|for|on|in|with|rs\.?|₹|\d+\s*(?:ml|l|g|kg))\b",
            known_brand.group(2),
            flags=re.IGNORECASE,
        )[0]
        variant_label = raw_var.strip(" ,.-(") or "Signature Edition"
    elif before_launch:
        shop_words = [
            w for w in before_launch.group(1).split()
            if w.lower() not in action_stopwords
        ]
        brand_label = " ".join(shop_words[:2]).upper() if shop_words else "BRAND"
    else:
        meaningful = [
            w for w in re.findall(r"[A-Za-z0-9&-]+", sku_brief)
            if w.lower() not in action_stopwords and not w.isdigit()
        ]
        if meaningful:
            brand_label = meaningful[0].upper()
            variant_label = " ".join(meaningful[1:4]) or "Signature Edition"

    pills = []
    for pat, label in globals().get("BENEFIT_CUE_PATTERNS", []):
        if re.search(pat, sku_brief, re.IGNORECASE) and label not in pills:
            pills.append(label)
        if len(pills) == 2:
            break
    if pack_format and len(pills) < 2:
        pills.append(pack_format.upper())

    return {
        "brand": brand_label[:18],
        "variant": variant_label[:42],
        "pack_format": pack_format,
        "price": price_tag,
        "net_wt": net_wt,
        "pills": pills,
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


def render_ad_mockup(
    spec: dict,
    palette_text: str,
    sku_brief: str = "",
    hero_image_uri: str | dict | None = None,
) -> None:
    colors = re.findall(r"#[0-9A-Fa-f]{6}", palette_text)
    primary = colors[0] if len(colors) > 0 else "#1B4332"
    surface = colors[1] if len(colors) > 1 else "#F4EFE6"
    accent = colors[2] if len(colors) > 2 else "#E07A5F"
    ink = colors[3] if len(colors) > 3 else "#1F2933"

    on_primary = ink if _is_light_hex(primary) else "#FFFFFF"
    sub_on_primary = _hex_to_rgba(ink, 0.8) if _is_light_hex(primary) else "rgba(255,255,255,0.82)"

    pack = _extract_pack_details(sku_brief)
    ratio = spec.get("aspect_ratio", "1:1")
    category_label, fallback_url = _match_product_photo(sku_brief, aspect_ratio=ratio)

    if isinstance(hero_image_uri, dict):
        img_src = hero_image_uri.get(ratio) or hero_image_uri.get("1:1") or fallback_url
    else:
        img_src = hero_image_uri or fallback_url

    fallback_safe = DEFAULT_PRODUCT_PHOTOS.get(ratio, DEFAULT_PRODUCT_PHOTOS["1:1"])
    headline = spec.get("headline", "")
    cta = spec.get("cta_text", "Shop Now")

    font_import = (
        "<style>"
        "@import url('https://fonts.googleapis.com/css2?family=Playfair+Display:wght@600;700&family=Plus+Jakarta+Sans:wght@500;600;700&display=swap');"
        ".bmis-ad-card{transition:transform .25s ease,box-shadow .25s ease;}"
        ".bmis-ad-card:hover{transform:translateY(-3px);box-shadow:0 18px 38px rgba(0,0,0,.28)!important;}"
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
        <div class="bmis-ad-card" style="position:relative;border-radius:16px;overflow:hidden;min-height:270px;display:flex;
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
            <img src="{img_src}" alt="{category_label}" onerror="this.onerror=null;this.src='{fallback_safe}';" style="width:100%;height:100%;object-fit:cover;display:block;" />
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
        <div class="bmis-ad-card" style="position:relative;border-radius:18px;overflow:hidden;min-height:470px;display:flex;
        flex-direction:column;justify-content:space-between;box-shadow:0 14px 32px rgba(0,0,0,0.16);
        border:1px solid rgba(0,0,0,0.08);">
          <img src="{img_src}" alt="{category_label}" onerror="this.onerror=null;this.src='{fallback_safe}';" style="position:absolute;inset:0;width:100%;height:100%;object-fit:cover;" />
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
        <div class="bmis-ad-card" style="position:relative;border-radius:16px;overflow:hidden;min-height:470px;display:flex;
        flex-direction:column;justify-content:space-between;box-shadow:0 14px 32px rgba(0,0,0,0.16);
        border:1px solid rgba(0,0,0,0.08);">
          <img src="{img_src}" alt="{category_label}" onerror="this.onerror=null;this.src='{fallback_safe}';" style="position:absolute;inset:0;width:100%;height:100%;object-fit:cover;" />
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