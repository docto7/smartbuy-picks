"""Central configuration loader for the International Pinterest Affiliate Suite."""

import os
from pathlib import Path
from dotenv import load_dotenv

ROOT_DIR = Path(__file__).resolve().parent
load_dotenv(ROOT_DIR / ".env")

DOCS_DIR = ROOT_DIR / "docs"
PAGES_DIR = DOCS_DIR / "p"
ASSETS_DIR = DOCS_DIR / "assets"
QUEUE_DIR = ROOT_DIR / "pins_queue"
DATA_DIR = ROOT_DIR / "data"
DB_PATH = DATA_DIR / "affiliate_automation.db"

BRAND_NAME = os.getenv("BRAND_NAME", "SmartBuy Picks").strip()
SITE_BASE_URL = os.getenv("SITE_BASE_URL", "https://docto7.github.io/smartbuy-picks").rstrip("/")

AMAZON_TAGS = {
    "US": os.getenv("AMAZON_US_TAG", "smartbuyloot-20").strip(),
    "UK": os.getenv("AMAZON_UK_TAG", "").strip(),
    "CA": os.getenv("AMAZON_CA_TAG", "").strip(),
    "DE": os.getenv("AMAZON_DE_TAG", "").strip(),
    "FR": os.getenv("AMAZON_FR_TAG", "").strip(),
    "IT": os.getenv("AMAZON_IT_TAG", "").strip(),
    "ES": os.getenv("AMAZON_ES_TAG", "").strip(),
    "IN": os.getenv("AMAZON_IN_TAG", "smartbuyloot-21").strip(),
}

AMAZON_DOMAINS = {
    "US": ("amazon.com", "United States ($)"),
    "UK": ("amazon.co.uk", "United Kingdom (£)"),
    "CA": ("amazon.ca", "Canada (CA$)"),
    "DE": ("amazon.de", "Germany (€)"),
    "FR": ("amazon.fr", "France (€)"),
    "IT": ("amazon.it", "Italy (€)"),
    "ES": ("amazon.es", "Spain (€)"),
    "IN": ("amazon.in", "India (₹)"),
}

AMAZON_ONELINK_SCRIPT_URL = os.getenv("AMAZON_ONELINK_SCRIPT_URL", "").strip()
PINTEREST_VERIFY_META = os.getenv("PINTEREST_VERIFY_META", "").strip()
PINTEREST_ACCESS_TOKEN = os.getenv("PINTEREST_ACCESS_TOKEN", "").strip()
PINTEREST_SANDBOX = os.getenv("PINTEREST_SANDBOX", "false").lower() == "true"
MAX_PINS_PER_DAY = int(os.getenv("MAX_PINS_PER_DAY", "2"))
