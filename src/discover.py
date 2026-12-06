"""Seasonal & sentiment-aware Amazon US product discovery and metadata parser."""

from dataclasses import dataclass, field
from datetime import datetime
import html as html_lib
import random
import re
from typing import Dict, List, Optional
import urllib.parse
import requests

from config import AMAZON_DOMAINS, AMAZON_TAGS

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130.0.0.0 Safari/537.36"
    ),
    "Accept-Language": "en-US,en;q=0.9",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
}

SEASONAL_TOPICS = {
    1: ("New Year Glow, Organization & Desk Reset", [
        "gold hoop earrings dainty", "desk cable management", "gua sha facial tool", "pantry organizer bins",
        "heatless hair curler silk", "travel jewelry organizer box", "milk frother handheld", "magsafe portable charger",
        "nylon crossbody bag everyday", "under sink organizer", "acrylic makeup organizer", "compression packing cubes",
    ]),
    2: ("Valentine Gifts, Jewelry & Cozy Home", [
        "layered gold necklace dainty", "travel jewelry organizer box", "milk frother coffee bar", "aesthetic vanity organizer",
        "gold hoop earrings dainty", "silk pillowcase hair", "sunset projection lamp", "nylon crossbody bag everyday",
        "claw clips matte neutral", "jewelry dish ceramic", "magsafe portable charger", "iced coffee glass tumbler",
    ]),
    3: ("Spring Style, Beauty & Home Refresh", [
        "nylon crossbody bag everyday", "heatless hair curler silk", "fridge organizer bins", "car vacuum portable",
        "gold hoop earrings dainty", "rotating makeup organizer", "compression packing cubes", "air fryer silicone liner",
        "claw clips matte neutral", "layered gold necklace dainty", "desk mat leather", "travel toiletry bag",
    ]),
    4: ("Spring Travel, Accessories & Kitchen", [
        "compression packing cubes", "gold hoop earrings dainty", "air fryer silicone liner", "rotating makeup organizer",
        "travel jewelry organizer box", "nylon crossbody bag everyday", "portable neck fan", "iced coffee glass tumbler",
        "gua sha facial tool", "desk cable management", "under bed storage", "layered gold necklace dainty",
    ]),
    5: ("Early Summer Style & Outdoor Living", [
        "claw clips matte neutral", "insulated tumbler handle", "travel toiletry bag", "outdoor solar pathway lights",
        "waterproof gold bracelet dainty", "nylon crossbody bag everyday", "portable neck fan", "compression packing cubes",
        "heatless hair curler silk", "gold hoop earrings dainty", "mini car vacuum", "iced coffee glass tumbler",
    ]),
    6: ("Summer Travel, Jewelry & Skincare", [
        "waterproof gold bracelet dainty", "portable neck fan", "packing cubes travel", "cold brew coffee maker",
        "gold hoop earrings dainty", "travel jewelry organizer box", "nylon crossbody bag everyday", "ice roller facial",
        "claw clips matte neutral", "magsafe portable charger", "insulated tumbler handle", "sunset projection lamp",
    ]),
    7: ("Mid-Summer Finds, Beauty & Dorm Prep", [
        "led vanity mirror", "magsafe portable charger", "dorm room organizer", "layered gold necklace dainty",
        "rotating makeup organizer", "travel jewelry organizer box", "nylon crossbody bag everyday", "desk lamp wireless",
        "claw clips matte neutral", "compression packing cubes", "milk frother handheld", "gold hoop earrings dainty",
    ]),
    8: ("Back-to-School, Desk Setup & Style", [
        "monitor stand riser", "nylon crossbody bag everyday", "ergonomic laptop stand", "travel jewelry organizer box",
        "acrylic desk organizer", "gold hoop earrings dainty", "magsafe portable charger", "led vanity mirror",
        "claw clips matte neutral", "insulated tumbler handle", "desk cable management", "heatless hair curler silk",
    ]),
    9: ("Fall Fashion, Jewelry & Cozy Home", [
        "gold hoop earrings dainty", "aesthetic throw blanket", "spice jar organizer set", "countertop coffee station",
        "layered gold necklace dainty", "nylon crossbody bag everyday", "sunset projection lamp", "gua sha facial tool",
        "claw clips matte neutral", "milk frother handheld", "rotating makeup organizer", "desk mat leather",
    ]),
    10: ("Autumn Hosting, Beauty & Warm Lighting", [
        "sunset projection lamp", "gua sha facial tool", "silicone utensil set", "claw clips matte neutral",
        "gold hoop earrings dainty", "aesthetic throw blanket", "countertop coffee station", "travel jewelry organizer box",
        "nylon crossbody bag everyday", "led vanity mirror", "spice jar organizer set", "magsafe portable charger",
    ]),
    11: ("Holiday Gift Guide: Jewelry, Beauty & Tech", [
        "layered gold necklace dainty", "led vanity mirror", "magsafe portable charger", "charcuterie board set",
        "travel jewelry organizer box", "heatless hair curler silk", "gold hoop earrings dainty", "milk frother handheld",
        "nylon crossbody bag everyday", "sunset projection lamp", "gua sha facial tool", "compression packing cubes",
    ]),
    12: ("Winter Gifts, Dainty Jewelry & Cozy Upgrades", [
        "dainty gold necklace gift", "travel jewelry organizer box", "heatless hair curler silk", "magsafe portable charger",
        "gold hoop earrings dainty", "led vanity mirror", "nylon crossbody bag everyday", "milk frother handheld",
        "claw clips matte neutral", "gua sha facial tool", "sunset projection lamp", "compression packing cubes",
        "rotating makeup organizer", "aesthetic throw blanket", "desk mat leather",
    ]),
}

POSITIVE_SENTIMENT_WORDS = (
    "love", "worth", "sturdy", "game changer", "life saver", "easy to assemble",
    "great quality", "looks great", "neat", "space saver", "recommend", "perfect",
    "durable", "amazing", "best purchase",
)
NEGATIVE_SENTIMENT_WORDS = (
    "broke", "cheap plastic", "flimsy", "missing parts", "returned", "waste of money",
    "disappointed", "leaks", "stopped working", "terrible", "defective",
)


@dataclass
class Product:
    asin: str
    title: str
    category: str = "Home Organization"
    price: str = ""
    rating: float = 0.0
    review_count: int = 0
    image_url: str = ""
    sentiment_score: float = 0.0
    sentiment_summary: str = ""
    seasonal_theme: str = ""
    source_url: str = ""
    affiliate_links: Dict[str, str] = field(default_factory=dict)


def extract_asin(url_or_asin: str) -> Optional[str]:
    """Extract a 10-character Amazon ASIN from a URL or return it if already an ASIN."""
    text = url_or_asin.strip()
    if re.fullmatch(r"[A-Z0-9]{10}", text):
        return text
    decoded = urllib.parse.unquote(text)
    for pattern in (
        r"/(?:dp|gp/product|d|product)/([A-Z0-9]{10})(?:[/?&#]|$)",
        r"/(B0[A-Z0-9]{8})(?:[/?&#]|$)",
        r"(?:asin|pd_rd_i)=([A-Z0-9]{10})",
    ):
        match = re.search(pattern, decoded, re.IGNORECASE)
        if match:
            return match.group(1).upper()
    return None


def build_regional_links(asin: str) -> Dict[str, str]:
    """Build Amazon affiliate links for US and all configured international stores."""
    links: Dict[str, str] = {}
    us_tag = AMAZON_TAGS.get("US", "")
    for code, (domain, _label) in AMAZON_DOMAINS.items():
        tag = AMAZON_TAGS.get(code, "")
        # Simplified OneLink countries (CA, UK, DE, FR, IT, ES) can use a dedicated tag if set,
        # or fall back to direct product URLs when OneLink JS handles localization.
        if tag:
            links[code] = f"https://www.{domain}/dp/{asin}?tag={tag}"
        elif code == "US" and us_tag:
            links[code] = f"https://www.{domain}/dp/{asin}?tag={us_tag}"
        else:
            links[code] = f"https://www.{domain}/dp/{asin}"
    return links


def get_seasonal_queries(month: Optional[int] = None) -> tuple[str, List[str]]:
    """Return the seasonal theme and daily-rotated search queries for the given or current month."""
    now = datetime.now()
    m = month or now.month
    theme, queries = SEASONAL_TOPICS.get(m, SEASONAL_TOPICS[12])
    rotated = list(queries)
    random.Random(now.strftime("%Y-%m-%d")).shuffle(rotated)
    return theme, rotated


def _is_blocked(html_text: str) -> bool:
    lower = html_text.lower()
    return "validatecaptcha" in lower or "enter the characters you see below" in lower


def _score_sentiment(html_text: str, rating: float, review_count: int) -> tuple[float, str]:
    lower = html_text.lower()
    pos = sum(lower.count(w) for w in POSITIVE_SENTIMENT_WORDS)
    neg = sum(lower.count(w) for w in NEGATIVE_SENTIMENT_WORDS)
    base = (rating / 5.0) * 60.0 if rating else 35.0
    volume_bonus = min(20.0, (review_count / 500.0) * 10.0) if review_count else 0.0
    sentiment_delta = min(20.0, max(-20.0, (pos - neg * 2) * 2.5))
    score = round(min(100.0, max(0.0, base + volume_bonus + sentiment_delta)), 1)
    summary = f"{rating:.1f}★ ({review_count:,} reviews) • +{pos}/-{neg} sentiment signals"
    return score, summary


def fetch_product_by_asin(asin: str, category: str = "Home Organization", seasonal_theme: str = "") -> Optional[Product]:
    """Fetch product title, price, rating, image, and sentiment from Amazon.com."""
    url = f"https://www.amazon.com/dp/{asin}"
    try:
        resp = requests.get(url, headers=HEADERS, timeout=15)
        if resp.status_code != 200 or _is_blocked(resp.text):
            return None
        txt = resp.text
    except requests.RequestException:
        return None

    title_m = re.search(r'id="productTitle"[^>]*>(.*?)</span>', txt, re.S | re.I)
    if not title_m:
        title_m = re.search(r"<title>(.*?)</title>", txt, re.S | re.I)
    title = html_lib.unescape(re.sub(r"<[^>]+>", "", title_m.group(1))).strip() if title_m else f"Amazon Find {asin}"
    title = re.sub(r"^Amazon\.com:\s*", "", title).strip()

    price_m = re.search(r'class="a-offscreen"[^>]*>(\$[\d,.]+)<', txt)
    price = price_m.group(1) if price_m else ""

    rating_m = re.search(r"([\d.]+)\s+out of\s+5\s+stars", txt)
    rating = float(rating_m.group(1)) if rating_m else 4.5

    rev_m = re.search(r'id="acrCustomerReviewText"[^>]*>([\d,]+)\s+ratings', txt)
    review_count = int(rev_m.group(1).replace(",", "")) if rev_m else 0

    img_m = re.search(r'"hiRes":"(https://m\.media-amazon\.com/images/I/[^"]+)"', txt)
    if not img_m:
        img_m = re.search(r'"large":"(https://m\.media-amazon\.com/images/I/[^"]+)"', txt)
    image_url = img_m.group(1) if img_m else ""

    score, summary = _score_sentiment(txt, rating, review_count)
    return Product(
        asin=asin,
        title=title,
        category=category,
        price=price,
        rating=rating,
        review_count=review_count,
        image_url=image_url,
        sentiment_score=score,
        sentiment_summary=summary,
        seasonal_theme=seasonal_theme,
        source_url=url,
        affiliate_links=build_regional_links(asin),
    )


def search_amazon_us(query: str, limit: int = 5, min_rating: float = 4.3) -> List[Product]:
    """Search Amazon.com for a query and return top products sorted by sentiment score."""
    encoded = urllib.parse.quote_plus(query)
    url = f"https://www.amazon.com/s?k={encoded}&s=exact-aware-popularity-rank"
    try:
        resp = requests.get(url, headers=HEADERS, timeout=15)
        if resp.status_code != 200 or _is_blocked(resp.text):
            return []
        txt = resp.text
    except requests.RequestException:
        return []

    theme, _ = get_seasonal_queries()
    asins = []
    for m in re.findall(r'data-asin="([A-Z0-9]{10})"', txt):
        if m not in asins:
            asins.append(m)
        if len(asins) >= limit * 2:
            break

    products: List[Product] = []
    for asin in asins:
        prod = fetch_product_by_asin(asin, category=query.title(), seasonal_theme=theme)
        if prod and prod.rating >= min_rating and prod.image_url:
            products.append(prod)
        if len(products) >= limit:
            break

    products.sort(key=lambda p: p.sentiment_score, reverse=True)
    return products
