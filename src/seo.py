"""US & UK SEO generator for Pinterest Pins (Title, Description, Alt Text, Board)."""

from dataclasses import dataclass
from datetime import datetime
import re
from src.discover import Product


@dataclass
class PinSEO:
    title: str
    description: str
    alt_text: str
    board_name: str
    headline: str


BOARD_RULES = [
    (("necklace", "earring", "bracelet", "ring", "jewelry", "jewellery", "pendant", "hoop"), "Dainty Jewelry & Everyday Accessories"),
    (("makeup", "skincare", "vanity", "hair", "mirror", "beauty", "gua sha", "curler", "roller"), "Beauty & Skincare Must-Haves"),
    (("bag", "crossbody", "tote", "claw clip", "fashion", "outfit", "apparel", "scarf"), "Everyday Fashion & Bags"),
    (("kitchen", "air fryer", "coffee", "frother", "spice", "meal", "utensil", "pod"), "Kitchen Gadgets & Meal Prep"),
    (("desk", "monitor", "laptop", "cable", "lamp", "charger", "magsafe", "tech"), "Desk Setup & Tech Upgrades"),
    (("travel", "packing", "luggage", "toiletry", "car", "portable"), "Travel & Everyday Life Hacks"),
    (("sink", "cabinet", "organizer", "storage", "rack", "bin", "closet", "pantry"), "Amazon Home Organization Finds"),
]

# Blend US + UK search vocabulary naturally so Pins rank in both US and UK search
US_UK_SYNONYMS = {
    "organizer": "organizer / storage caddy",
    "countertop": "countertop & worktop",
    "cabinet": "cabinet & cupboard",
    "closet": "closet & wardrobe",
    "trash": "trash & bin",
    "apartment": "apartment & flat",
}


def pick_board(title: str, category: str) -> str:
    combined = f"{title} {category}".lower()
    for keywords, board in BOARD_RULES:
        if any(k in combined for k in keywords):
            return board
    return "Best Amazon Finds Under $30"


def _clean_short_title(raw_title: str, max_len: int = 92) -> str:
    # Remove noisy SKU/parenthetical clutter at the end of Amazon titles
    short = re.split(r"\s*[-|,–]\s*(?:for|with|pack of|\d+\s*pcs)", raw_title, maxsplit=1, flags=re.I)[0]
    short = re.sub(r"\([^)]*\)", "", short).strip()
    words = short.split()
    out = []
    for w in words:
        if len(" ".join(out + [w])) > max_len:
            break
        out.append(w)
    return " ".join(out) if out else raw_title[:max_len]


def generate_pin_seo(product: Product) -> PinSEO:
    """Generate US + UK SEO metadata with required affiliate disclosure."""
    short_title = _clean_short_title(product.title)
    board = pick_board(product.title, product.category)
    month_name = datetime.now().strftime("%B")

    # Add UK/US dual keyword enrichment
    extra_terms = []
    lower_t = short_title.lower()
    for us_word, dual in US_UK_SYNONYMS.items():
        if us_word in lower_t:
            extra_terms.append(dual)
    dual_phrase = f" Perfect for {extra_terms[0]} setups." if extra_terms else ""

    rating_str = f"Rated {product.rating:.1f}★" if product.rating else "Top-rated find"
    price_str = f" ({product.price})" if product.price else ""
    headline = _clean_short_title(short_title, max_len=48)

    if "Jewelry" in board:
        hashtags = "#daintyjewelry #jewelryfinds #giftideas #usdeals #ukfashion #smartbuypicks"
        angle = "Thoughtful everyday accessory & giftable pick for US & UK shoppers."
    elif "Beauty" in board:
        hashtags = "#beautyfinds #skincarefinds #haircare #usdeals #ukbeauty #smartbuypicks"
        angle = "Viral self-care & beauty routine upgrade loved by US & UK shoppers."
    elif "Fashion" in board:
        hashtags = "#everydaystyle #fashionfinds #outfitinspo #usdeals #ukfashion #smartbuypicks"
        angle = "Versatile everyday style staple for US & UK wardrobes."
    elif "Desk" in board:
        hashtags = "#techfinds #desksetup #appleaccessories #usdeals #uktech #smartbuypicks"
        angle = "Smart everyday tech upgrade for US & UK setups."
    elif "Travel" in board:
        hashtags = "#travelessentials #packinghacks #travelfinds #usdeals #uktravel #smartbuypicks"
        angle = "Practical travel & on-the-go essential for US & UK trips."
    else:
        hashtags = "#amazonfinds #homeorganization #ukhome #usdeals #smartbuypicks"
        angle = "Ideal for US & UK homes looking for practical, clutter-free everyday upgrades."

    description = (
        f"#ad #affiliate {short_title}{price_str} — {rating_str} Amazon bestseller for {month_name}!"
        f"{dual_phrase} {angle} "
        f"Tap through to check current price & availability on your local Amazon store. ✨ {hashtags}"
    )

    alt_text = (
        f"{short_title} product photo featured as a curated Amazon home and lifestyle find."
    )

    return PinSEO(
        title=short_title[:100],
        description=description[:500],
        alt_text=alt_text[:500],
        board_name=board,
        headline=headline,
    )
