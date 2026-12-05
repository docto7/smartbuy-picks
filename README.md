# SmartBuy Picks — International Pinterest & Amazon Affiliate Automation

Automated pipeline for **US, UK, Canada, EU5, and India** affiliate marketing:
1. **Seasonal & Sentiment Product Finder** (`src/discover.py`) — picks monthly trending Amazon US queries and scores products by rating, review volume, and review sentiment.
2. **US + UK SEO Copywriter** (`src/seo.py`) — writes Pin Titles, `#ad #affiliate` Descriptions, Alt Text, and Boards using US + UK search vocabulary.
3. **Vertical Pin & Video Builder** (`src/media_builder.py`) — converts `.avif`/`.webp`/`.png` to `1000×1500` (`2:3`) Pin cards and pads `16:9` videos to `9:16` vertical `.mp4`.
4. **GitHub Pages OneLink Bridge** (`src/site_builder.py` → `docs/`) — builds `docs/index.html` and `docs/p/<asin>.html` with regional Amazon buttons and Amazon OneLink OneTag JS support.
5. **Pinterest API v5 Auto-Poster** (`src/pinterest_api.py`) — safely posts up to `MAX_PINS_PER_DAY` (default `3`) with SQLite deduplication.

---

## Quick Setup

```bash
cp .env.example .env
# Edit .env with your AMAZON_US_TAG (e.g. smartbuyloot-20) and SITE_BASE_URL
```

### 1. Create the Separate GitHub Repo & Enable GitHub Pages
1. On GitHub (`docto7`), create a new public repository, e.g. **`smartbuy-picks`**.
2. Push this project to it:
   ```bash
   git init -b main
   git add .
   git commit -m "Initial SmartBuy Picks automation"
   git remote add origin https://github.com/docto7/smartbuy-picks.git
   git push -u origin main
   ```
3. In the repo on GitHub: **Settings → Pages → Source: Deploy from a branch → Branch: `main`, Folder: `/docs` → Save**.
4. Your live site will be at `https://docto7.github.io/smartbuy-picks/`.

### 2. Claim Your Site on Pinterest & Enable OneLink
1. In **Pinterest Business → Settings → Claimed accounts → Websites → Claim**, copy the `p:domain_verify` content code into `PINTEREST_VERIFY_META` in `.env`.
2. In **Amazon Associates US (`affiliate-program.amazon.com`) → Tools → OneLink → Get Started**, enable **Canada + UK + DE + FR + IT + ES**, copy your OneTag script URL into `AMAZON_ONELINK_SCRIPT_URL` in `.env`, and add `https://docto7.github.io/smartbuy-picks/` to your Associates Websites list.

### 3. Run Commands
- **Process a specific product (with optional local image/video):**
  ```bash
  python3 run_pipeline.py --asin B0CFQFMC4F --title "REALINN 2-Tier Sliding Under Sink Organizer" --image pins/7190ZkFw6KL._AC_SL1500_.jpg
  ```
- **Run seasonal auto-discovery:**
  ```bash
  python3 run_pipeline.py --auto --limit 3
  ```
- **Publish via Pinterest API v5 & push updated site:**
  ```bash
  python3 run_pipeline.py --auto --limit 3 --publish --push
  ```
