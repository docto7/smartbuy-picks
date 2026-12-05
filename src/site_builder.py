"""Static GitHub Pages generator (docs/index.html, docs/p/<asin>.html, and docs/rss.xml) with OneLink support."""

from email.utils import formatdate
import html
import json
from pathlib import Path
from typing import List

from config import (
    AMAZON_DOMAINS,
    AMAZON_ONELINK_SCRIPT_URL,
    ASSETS_DIR,
    BRAND_NAME,
    DOCS_DIR,
    PAGES_DIR,
    PINTEREST_VERIFY_META,
    SITE_BASE_URL,
)
from src.discover import Product
from src.seo import PinSEO

CATALOG_JSON = DOCS_DIR / "catalog.json"

BASE_CSS = """
:root { --bg:#faf8f5; --card:#ffffff; --ink:#18222f; --muted:#5c6672; --accent:#f6c453; --border:#e6e0d6; }
* { box-sizing: border-box; }
body { margin:0; font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif; background:var(--bg); color:var(--ink); line-height:1.55; }
.wrap { max-width:960px; margin:0 auto; padding:24px 16px 48px; }
header { display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:12px; padding-bottom:16px; border-bottom:1px solid var(--border); margin-bottom:24px; }
.brand { font-weight:800; font-size:1.35rem; text-decoration:none; color:var(--ink); }
.disclosure { font-size:.82rem; color:var(--muted); background:#fff; border:1px solid var(--border); padding:8px 12px; border-radius:8px; margin-bottom:20px; }
.grid { display:grid; grid-template-columns:repeat(auto-fill, minmax(250px, 1fr)); gap:18px; }
.card { background:var(--card); border:1px solid var(--border); border-radius:14px; overflow:hidden; display:flex; flex-direction:column; transition:transform .15s; }
.card:hover { transform:translateY(-2px); }
.card img { width:100%; height:240px; object-fit:contain; background:#fff; padding:12px; }
.card-body { padding:14px 16px 18px; display:flex; flex-direction:column; gap:8px; flex:1; }
.card-title { font-weight:700; font-size:1rem; margin:0; }
.meta { font-size:.85rem; color:var(--muted); }
.btn { display:inline-block; text-align:center; background:var(--ink); color:#fff; text-decoration:none; padding:11px 16px; border-radius:10px; font-weight:700; margin-top:auto; }
.btn-primary { background:var(--ink); color:var(--accent); font-size:1.05rem; padding:14px 20px; }
.regions { display:flex; flex-wrap:wrap; gap:8px; margin-top:12px; }
.btn-sec { background:#fff; color:var(--ink); border:1px solid var(--border); padding:8px 12px; border-radius:8px; text-decoration:none; font-size:.88rem; font-weight:600; }
.detail { background:var(--card); border:1px solid var(--border); border-radius:16px; padding:24px; display:grid; grid-template-columns:1fr 1.2fr; gap:24px; align-items:start; }
.detail img { width:100%; max-height:420px; object-fit:contain; }
@media (max-width:720px) { .detail { grid-template-columns:1fr; } }
"""


def _head_extras() -> str:
    parts = []
    if PINTEREST_VERIFY_META:
        parts.append(f'<meta name="p:domain_verify" content="{html.escape(PINTEREST_VERIFY_META)}"/>')
    return "\n  ".join(parts)


def _onelink_snippet() -> str:
    if not AMAZON_ONELINK_SCRIPT_URL:
        return ""
    return f'<script src="{html.escape(AMAZON_ONELINK_SCRIPT_URL)}" async></script>'


def build_product_page(product: Product, seo: PinSEO, asset_rel_path: str) -> str:
    """Build docs/p/<asin>.html and return its public GitHub Pages URL."""
    PAGES_DIR.mkdir(parents=True, exist_ok=True)
    DOCS_DIR.mkdir(parents=True, exist_ok=True)

    us_url = product.affiliate_links.get("US", f"https://www.amazon.com/dp/{product.asin}")
    region_buttons = []
    for code in ("US", "UK", "CA", "DE", "FR", "IT", "ES", "IN"):
        if code in product.affiliate_links:
            _, label = AMAZON_DOMAINS[code]
            region_buttons.append(
                f'<a class="btn-sec" href="{html.escape(product.affiliate_links[code])}" rel="nofollow sponsored" target="_blank">{html.escape(label)}</a>'
            )

    page_html = f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8"/>
  <meta name="viewport" content="width=device-width,initial-scale=1"/>
  <title>{html.escape(seo.title)} | {html.escape(BRAND_NAME)}</title>
  <meta name="description" content="{html.escape(seo.description)}"/>
  {_head_extras()}
  <style>{BASE_CSS}</style>
</head>
<body>
  <div class="wrap">
    <header>
      <a class="brand" href="../index.html">{html.escape(BRAND_NAME)}</a>
      <span class="meta">{html.escape(seo.board_name)}</span>
    </header>
    <div class="disclosure">
      <strong>Disclosure (#ad):</strong> As an Amazon Associate, {html.escape(BRAND_NAME)} earns from qualifying purchases at no extra cost to you.
    </div>
    <div class="detail">
      <div><img src="../{html.escape(asset_rel_path)}" alt="{html.escape(seo.alt_text)}"/></div>
      <div>
        <h1 style="margin-top:0">{html.escape(seo.title)}</h1>
        <p class="meta">★ {product.rating:.1f} rating {f"• {product.price}" if product.price else ""} • {html.escape(product.sentiment_summary)}</p>
        <p>{html.escape(seo.description)}</p>
        <p><a class="btn btn-primary" href="{html.escape(us_url)}" rel="nofollow sponsored" target="_blank">Check Today's Price on Amazon →</a></p>
        <p class="meta" style="margin-bottom:6px"><strong>Shop in your country:</strong></p>
        <div class="regions">
          {" ".join(region_buttons)}
        </div>
      </div>
    </div>
  </div>
  {_onelink_snippet()}
</body>
</html>
"""
    (PAGES_DIR / f"{product.asin}.html").write_text(page_html, encoding="utf-8")

    # Update catalog.json and rebuild index.html
    catalog = []
    if CATALOG_JSON.exists():
        try:
            catalog = json.loads(CATALOG_JSON.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            catalog = []

    catalog = [item for item in catalog if item.get("asin") != product.asin]
    catalog.insert(0, {
        "asin": product.asin,
        "title": seo.title,
        "description": seo.description,
        "board": seo.board_name,
        "price": product.price,
        "rating": product.rating,
        "asset": asset_rel_path,
        "pin_asset": f"assets/{product.asin}_pin.jpg",
        "us_url": us_url,
        "pub_date": formatdate(usegmt=True),
    })
    CATALOG_JSON.write_text(json.dumps(catalog, indent=2), encoding="utf-8")
    rebuild_index_page(catalog)
    rebuild_rss_feed(catalog)
    return f"{SITE_BASE_URL}/p/{product.asin}.html"


BOARD_RSS_SLUGS = {
    "Dainty Jewelry & Everyday Accessories": "rss-jewelry.xml",
    "Beauty & Skincare Must-Haves": "rss-beauty.xml",
    "Everyday Fashion & Bags": "rss-fashion.xml",
    "Kitchen Gadgets & Meal Prep": "rss-kitchen.xml",
    "Desk Setup & Tech Upgrades": "rss-tech.xml",
    "Travel & Everyday Life Hacks": "rss-travel.xml",
    "Amazon Home Organization Finds": "rss-home.xml",
    "Best Amazon Finds Under $30": "rss-deals.xml",
}


def _build_rss_xml(items: List[dict], feed_title: str) -> str:
    items_xml = []
    for item in items[:50]:
        asin = item["asin"]
        link = f"{SITE_BASE_URL}/p/{asin}.html"
        pin_rel = item.get("pin_asset") or item.get("asset", "")
        img_path = DOCS_DIR / pin_rel
        if not img_path.exists():
            pin_rel = item.get("asset", "")
        img_url = f"{SITE_BASE_URL}/{pin_rel}" if pin_rel else ""
        title = html.escape(item.get("title", asin))
        desc = html.escape(item.get("description") or f"#ad #affiliate {title}")
        pub = html.escape(item.get("pub_date") or formatdate(usegmt=True))
        media_tag = f'\n      <media:content url="{html.escape(img_url)}" medium="image" type="image/jpeg"/>\n      <enclosure url="{html.escape(img_url)}" type="image/jpeg" length="0"/>' if img_url else ""
        items_xml.append(f"""    <item>
      <title>{title}</title>
      <link>{html.escape(link)}</link>
      <guid isPermaLink="true">{html.escape(link)}</guid>
      <pubDate>{pub}</pubDate>
      <description>{desc}</description>{media_tag}
    </item>""")

    return f"""<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0" xmlns:media="http://search.yahoo.com/mrss/">
  <channel>
    <title>{html.escape(feed_title)}</title>
    <link>{html.escape(SITE_BASE_URL)}/</link>
    <description>Curated Amazon finds for US, UK &amp; global shoppers.</description>
    <language>en-us</language>
{chr(10).join(items_xml)}
  </channel>
</rss>
"""


def rebuild_rss_feed(catalog: List[dict]) -> Path:
    """Rebuild master docs/rss.xml and per-board RSS feeds for Pinterest."""
    DOCS_DIR.mkdir(parents=True, exist_ok=True)
    out = DOCS_DIR / "rss.xml"
    out.write_text(_build_rss_xml(catalog, BRAND_NAME), encoding="utf-8")

    by_board: dict[str, List[dict]] = {}
    for item in catalog:
        board = item.get("board", "Best Amazon Finds Under $30")
        by_board.setdefault(board, []).append(item)

    for board, items in by_board.items():
        slug = BOARD_RSS_SLUGS.get(board, "rss-other.xml")
        (DOCS_DIR / slug).write_text(_build_rss_xml(items, f"{BRAND_NAME} — {board}"), encoding="utf-8")

    return out


def rebuild_index_page(catalog: List[dict]) -> Path:
    """Rebuild docs/index.html from docs/catalog.json."""
    DOCS_DIR.mkdir(parents=True, exist_ok=True)
    ASSETS_DIR.mkdir(parents=True, exist_ok=True)
    cards = []
    for item in catalog:
        cards.append(f"""
      <article class="card">
        <img src="{html.escape(item['asset'])}" alt="{html.escape(item['title'])}"/>
        <div class="card-body">
          <span class="meta">{html.escape(item.get('board', 'Top Pick'))} • ★ {item.get('rating', 4.5):.1f}</span>
          <h2 class="card-title">{html.escape(item['title'])}</h2>
          <a class="btn" href="p/{html.escape(item['asin'])}.html">View Deal &amp; Store Links</a>
        </div>
      </article>""")

    index_html = f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8"/>
  <meta name="viewport" content="width=device-width,initial-scale=1"/>
  <title>{html.escape(BRAND_NAME)} — Curated Home, Kitchen &amp; Tech Finds</title>
  <meta name="description" content="Curated Amazon home organization, kitchen gadgets, and everyday finds for US, UK, Canada, and EU shoppers."/>
  {_head_extras()}
  <style>{BASE_CSS}</style>
</head>
<body>
  <div class="wrap">
    <header>
      <a class="brand" href="index.html">{html.escape(BRAND_NAME)}</a>
      <span class="meta">US • UK • CA • EU • IN</span>
    </header>
    <div class="disclosure">
      <strong>Affiliate Disclosure (#ad):</strong> As an Amazon Associate, {html.escape(BRAND_NAME)} earns from qualifying purchases.
    </div>
    <section class="grid">
      {"".join(cards) if cards else '<p class="meta">No products added yet. Run <code>python3 run_pipeline.py --auto</code> to populate deals.</p>'}
    </section>
  </div>
  {_onelink_snippet()}
</body>
</html>
"""
    out = DOCS_DIR / "index.html"
    out.write_text(index_html, encoding="utf-8")
    return out
