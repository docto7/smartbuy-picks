"""Main orchestrator CLI for the International Pinterest & Amazon Affiliate Suite."""

import argparse
import csv
import json
from pathlib import Path
import shutil
import subprocess
from typing import List, Optional

from config import ASSETS_DIR, BRAND_NAME, DOCS_DIR, QUEUE_DIR, ROOT_DIR, SITE_BASE_URL
from src.discover import (
    Product,
    build_regional_links,
    extract_asin,
    fetch_product_by_asin,
    get_seasonal_queries,
    search_amazon_us,
)
from src.media_builder import (
    convert_video_to_vertical,
    create_vertical_pin_card,
    download_or_convert_image,
)
from src.pinterest_api import auto_ran_today, publish_pin, record_auto_run
from src.seo import generate_pin_seo
from src.site_builder import build_product_page


def process_product(
    product: Product,
    local_image: Optional[str] = None,
    local_video: Optional[str] = None,
    do_publish: bool = False,
) -> dict:
    """Build Pin media, US+UK SEO copy, GitHub Pages product page, and optionally publish."""
    seo = generate_pin_seo(product)

    item_dir = QUEUE_DIR / product.asin
    item_dir.mkdir(parents=True, exist_ok=True)
    ASSETS_DIR.mkdir(parents=True, exist_ok=True)

    raw_jpg = item_dir / f"{product.asin}_raw.jpg"
    img_src = local_image or product.image_url
    converted = download_or_convert_image(img_src, raw_jpg) if img_src else None

    pin_jpg = item_dir / f"{product.asin}_pin.jpg"
    site_asset_rel = f"assets/{product.asin}.jpg"
    site_asset_path = ASSETS_DIR / f"{product.asin}.jpg"

    if converted and converted.exists():
        shutil.copy2(converted, site_asset_path)
        create_vertical_pin_card(
            product_jpg=converted,
            out_pin_jpg=pin_jpg,
            headline=seo.headline,
            rating=product.rating or 4.5,
            price=product.price,
            brand=BRAND_NAME,
        )
        shutil.copy2(pin_jpg, ASSETS_DIR / f"{product.asin}_pin.jpg")

    vertical_video = None
    if local_video:
        vertical_video = convert_video_to_vertical(Path(local_video), item_dir / f"{product.asin}_vertical.mp4")

    page_url = build_product_page(product, seo, site_asset_rel)
    _update_bulk_csv(
        title=seo.title,
        media_url=f"{SITE_BASE_URL}/assets/{product.asin}_pin.jpg" if pin_jpg.exists() else "",
        board=seo.board_name,
        description=seo.description,
        link=page_url,
    )

    metadata = {
        "asin": product.asin,
        "title": seo.title,
        "description": seo.description,
        "alt_text": seo.alt_text,
        "board_name": seo.board_name,
        "rating": product.rating,
        "price": product.price,
        "sentiment_summary": product.sentiment_summary,
        "bridge_page_url": page_url,
        "affiliate_links": product.affiliate_links,
        "pin_image": str(pin_jpg) if pin_jpg.exists() else "",
        "vertical_video": str(vertical_video) if vertical_video else "",
    }
    (item_dir / "pin.json").write_text(json.dumps(metadata, indent=2), encoding="utf-8")

    publish_result = {"ok": False, "reason": "Queued locally (run with --publish to post)."}
    if do_publish and pin_jpg.exists():
        publish_result = publish_pin(
            asin=product.asin,
            image_path=pin_jpg,
            title=seo.title,
            description=seo.description,
            alt_text=seo.alt_text,
            board_name=seo.board_name,
            destination_url=page_url,
        )

    metadata["publish_result"] = publish_result
    return metadata


def _update_bulk_csv(title: str, media_url: str, board: str, description: str, link: str) -> None:
    """Maintain pins_queue/pinterest_bulk_upload.csv for Pinterest's Bulk Create Pins tool."""
    QUEUE_DIR.mkdir(parents=True, exist_ok=True)
    csv_path = QUEUE_DIR / "pinterest_bulk_upload.csv"
    fieldnames = ["Title", "Media URL", "Pinterest board", "Thumbnail", "Description", "Link", "Publish date", "Keywords"]
    rows = []
    if csv_path.exists():
        with csv_path.open("r", newline="", encoding="utf-8") as f:
            rows = [r for r in csv.DictReader(f) if r.get("Link") != link]
    rows.insert(0, {
        "Title": title,
        "Media URL": media_url,
        "Pinterest board": board,
        "Thumbnail": "",
        "Description": description,
        "Link": link,
        "Publish date": "",
        "Keywords": "amazon finds, home organization, us deals, uk home",
    })
    with csv_path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def push_to_github(message: str = "Update affiliate deal pages") -> None:
    subprocess.run(["git", "add", "docs/"], cwd=ROOT_DIR, check=True)
    diff = subprocess.run(["git", "diff", "--cached", "--quiet"], cwd=ROOT_DIR)
    if diff.returncode != 0:
        subprocess.run(["git", "commit", "-m", message], cwd=ROOT_DIR, check=True)
        subprocess.run(["git", "push"], cwd=ROOT_DIR, check=True)
        print("Pushed updated docs/ to GitHub Pages.")
    else:
        print("No changes in docs/ to push.")


def main() -> None:
    parser = argparse.ArgumentParser(description="International Pinterest & Amazon Affiliate Automation")
    parser.add_argument("--asin", help="Amazon US URL or 10-char ASIN to process")
    parser.add_argument("--title", help="Fallback title if Amazon blocks scraping")
    parser.add_argument("--image", help="Optional local image path (.jpg/.png/.avif)")
    parser.add_argument("--video", help="Optional local video path (.mp4) to pad to 9:16")
    parser.add_argument("--query", help="Search Amazon.com for a keyword and process top results")
    parser.add_argument("--auto", action="store_true", help="Run seasonal + sentiment discovery for current month")
    parser.add_argument("--force", action="store_true", help="Bypass once-per-day cooldown for --auto")
    parser.add_argument("--limit", type=int, default=2, help="Max products per run")
    parser.add_argument("--publish", action="store_true", help="Publish generated Pins via Pinterest API v5")
    parser.add_argument("--push", action="store_true", help="Commit & push docs/ to GitHub Pages")
    args = parser.parse_args()

    results: List[dict] = []

    if args.asin:
        asin = extract_asin(args.asin)
        if not asin:
            raise SystemExit(f"Could not extract ASIN from: {args.asin}")
        prod = fetch_product_by_asin(asin)
        if not prod:
            prod = Product(
                asin=asin,
                title=args.title or f"Curated Amazon Find ({asin})",
                rating=4.6,
                sentiment_summary="Manual / local asset fallback",
                affiliate_links=build_regional_links(asin),
            )
        elif args.title:
            prod.title = args.title
        results.append(process_product(prod, local_image=args.image, local_video=args.video, do_publish=args.publish))

    elif args.query:
        for prod in search_amazon_us(args.query, limit=args.limit):
            results.append(process_product(prod, do_publish=args.publish))

    elif args.auto:
        if auto_ran_today() and not args.force:
            print("Daily --auto run already completed today. Use --force to override.")
            return
        theme, queries = get_seasonal_queries()
        print(f"Seasonal theme: {theme}")
        existing_asins = set()
        cat_file = DOCS_DIR / "catalog.json"
        if cat_file.exists():
            try:
                existing_asins = {item.get("asin") for item in json.loads(cat_file.read_text(encoding="utf-8"))}
            except Exception:
                existing_asins = set()
        for q in queries:
            if len(results) >= args.limit:
                break
            for prod in search_amazon_us(q, limit=3):
                if prod.asin in existing_asins:
                    continue
                existing_asins.add(prod.asin)
                results.append(process_product(prod, do_publish=args.publish))
                break
        if results:
            record_auto_run()

    else:
        parser.print_help()
        return

    print(json.dumps(results, indent=2))
    if args.push:
        push_to_github()


if __name__ == "__main__":
    main()
