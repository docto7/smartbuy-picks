"""Official Pinterest API v5 client with daily rate-limit & SQLite dedup."""

import base64
from datetime import datetime
from pathlib import Path
import sqlite3
from typing import Dict, Optional
import requests

from config import DB_PATH, MAX_PINS_PER_DAY, PINTEREST_ACCESS_TOKEN, PINTEREST_SANDBOX


def _base_url() -> str:
    return "https://api-sandbox.pinterest.com/v5" if PINTEREST_SANDBOX else "https://api.pinterest.com/v5"


def init_db() -> None:
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS posted_pins (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            asin TEXT UNIQUE NOT NULL,
            pin_id TEXT,
            board_name TEXT,
            destination_url TEXT,
            posted_date TEXT NOT NULL,
            created_at TEXT NOT NULL
        )
    """)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS auto_runs (
            run_date TEXT PRIMARY KEY,
            created_at TEXT NOT NULL
        )
    """)
    conn.commit()
    conn.close()


def auto_ran_today() -> bool:
    init_db()
    today = datetime.now().strftime("%Y-%m-%d")
    conn = sqlite3.connect(DB_PATH)
    row = conn.execute("SELECT 1 FROM auto_runs WHERE run_date = ?", (today,)).fetchone()
    conn.close()
    return row is not None


def record_auto_run() -> None:
    init_db()
    now = datetime.now()
    conn = sqlite3.connect(DB_PATH)
    conn.execute(
        "INSERT OR REPLACE INTO auto_runs (run_date, created_at) VALUES (?, ?)",
        (now.strftime("%Y-%m-%d"), now.isoformat()),
    )
    conn.commit()
    conn.close()


def already_posted(asin: str) -> bool:
    init_db()
    conn = sqlite3.connect(DB_PATH)
    row = conn.execute("SELECT 1 FROM posted_pins WHERE asin = ?", (asin,)).fetchone()
    conn.close()
    return row is not None


def pins_posted_today() -> int:
    init_db()
    today = datetime.now().strftime("%Y-%m-%d")
    conn = sqlite3.connect(DB_PATH)
    cnt = conn.execute("SELECT COUNT(*) FROM posted_pins WHERE posted_date = ?", (today,)).fetchone()[0]
    conn.close()
    return cnt


def record_posted_pin(asin: str, pin_id: str, board_name: str, destination_url: str) -> None:
    init_db()
    now = datetime.now()
    conn = sqlite3.connect(DB_PATH)
    conn.execute(
        "INSERT OR REPLACE INTO posted_pins (asin, pin_id, board_name, destination_url, posted_date, created_at) VALUES (?, ?, ?, ?, ?, ?)",
        (asin, pin_id, board_name, destination_url, now.strftime("%Y-%m-%d"), now.isoformat()),
    )
    conn.commit()
    conn.close()


def _headers() -> Dict[str, str]:
    return {
        "Authorization": f"Bearer {PINTEREST_ACCESS_TOKEN}",
        "Content-Type": "application/json",
    }


def get_or_create_board(board_name: str) -> Optional[str]:
    if not PINTEREST_ACCESS_TOKEN:
        return None
    r = requests.get(f"{_base_url()}/boards?page_size=100", headers=_headers(), timeout=15)
    if r.status_code == 200:
        for b in r.json().get("items", []):
            if b.get("name", "").strip().lower() == board_name.strip().lower():
                return b["id"]
    cr = requests.post(
        f"{_base_url()}/boards",
        headers=_headers(),
        json={"name": board_name, "privacy": "PUBLIC"},
        timeout=15,
    )
    if cr.status_code in (200, 201):
        return cr.json().get("id")
    return None


def publish_pin(
    asin: str,
    image_path: Path,
    title: str,
    description: str,
    alt_text: str,
    board_name: str,
    destination_url: str,
) -> dict:
    """Publish a Pin via Pinterest API v5 while respecting MAX_PINS_PER_DAY."""
    if not PINTEREST_ACCESS_TOKEN:
        return {"ok": False, "reason": "PINTEREST_ACCESS_TOKEN not set (saved locally in queue)."}
    if already_posted(asin):
        return {"ok": False, "reason": f"{asin} already posted."}
    if pins_posted_today() >= MAX_PINS_PER_DAY:
        return {"ok": False, "reason": f"Daily cap reached ({MAX_PINS_PER_DAY} pins/day)."}

    board_id = get_or_create_board(board_name)
    if not board_id:
        return {"ok": False, "reason": f"Could not find or create board '{board_name}'."}

    b64 = base64.b64encode(image_path.read_bytes()).decode("ascii")
    payload = {
        "board_id": board_id,
        "title": title[:100],
        "description": description[:500],
        "alt_text": alt_text[:500],
        "link": destination_url,
        "media_source": {
            "source_type": "image_base64",
            "content_type": "image/jpeg",
            "data": b64,
        },
    }
    resp = requests.post(f"{_base_url()}/pins", headers=_headers(), json=payload, timeout=30)
    if resp.status_code in (200, 201):
        pin_id = resp.json().get("id", "")
        record_posted_pin(asin, pin_id, board_name, destination_url)
        return {"ok": True, "pin_id": pin_id}
    return {"ok": False, "reason": f"HTTP {resp.status_code}: {resp.text[:250]}"}
