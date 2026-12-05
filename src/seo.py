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
    (("sink", "cabinet", "organizer", "storage", "rack", "bin", "closet", "pantry"), "Amazon Home Organization Finds"),
    (("kitchen", "air fryer", "coffee", "frother", "spice", "meal", "utensil"), "Kitchen Gadgets & Meal Prep"),
    (("desk", "monitor", "laptop", "cable", "lamp", "charger", "tech"), "Desk Setup & Tech Upgrades"),
    (("makeup", "skincare", "vanity", "hair", "mirror", "beauty"), "Beauty & Skincare Must-Haves"),
    (("travel", "packing", "luggage", "toiletry", "car"), "Travel & Everyday Life Hacks"),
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

    description = (
        f"#ad #affiliate {short_title}{price_str} — {rating_str} Amazon bestseller for {month_name}!"
        f"{dual_phrase} Ideal for US & UK homes looking for practical, clutter-free everyday upgrades. "
        f"Tap through to check current price & availability on your local Amazon store. ✨ "
        f"#amazonfinds #homeorganization #ukhome #usdeals #smartbuypicks"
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
