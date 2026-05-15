"""
ESPNcricinfo BULK Player Scraper  ─  v1
========================================
Reads player URLs from a CSV and scrapes all 5 sections for each player:
  1. Player Info       (name, born, age, role, education …)
  2. Career Stats      (Batting & Fielding + Bowling, all formats)
  3. T20 Stats         (tournament-wise Batting & Bowling)
  4. Records           (milestones with rank + competition)
  5. Recent Matches    (Match | Bat | Wkt | Date | Ground | Format)

Features:
  ✓ Resume support     — already-scraped players are skipped (individual JSON cache)
  ✓ Progress bar       — shows current player, count, ETA
  ✓ Rate limiting      — polite delay between requests (no hammering)
  ✓ Error handling     — failed players logged, scraping continues
  ✓ Single merged JSON — all_players.json with every player's data
  ✓ Error log          — failed_players.csv lists failures + reason

Install:
    pip install selenium webdriver-manager

Run:
    python espncricinfo_bulk_scraper.py
    python espncricinfo_bulk_scraper.py player_links.csv
    python espncricinfo_bulk_scraper.py player_links.csv --no-headless   (watch browser)
    python espncricinfo_bulk_scraper.py player_links.csv --delay 8       (custom delay)
    python espncricinfo_bulk_scraper.py player_links.csv --fresh         (ignore cache)
"""

import csv
import json
import sys
import time
import argparse
import traceback
from datetime import datetime, timedelta
from pathlib import Path

from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.firefox.options import Options
from selenium.webdriver.firefox.service import Service
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from webdriver_manager.firefox import GeckoDriverManager


# ════════════════════════════════════════════════
#  CONFIG  (override via CLI args)
# ════════════════════════════════════════════════
DEFAULT_CSV    = "playerslink.csv"
CACHE_DIR      = Path("player_cache")        # individual JSON files per player
OUTPUT_JSON    = Path("all_players.json")    # merged output
FAILED_CSV     = Path("failed_players.csv")  # players that errored
PAGE_WAIT      = 10       # seconds after page load for JS
SCROLL_PAUSE   = 1.0      # seconds after full scroll
DELAY_BETWEEN  = 6        # seconds between players (polite crawling)
HEADLESS       = True
DEBUG_HTML     = True     # save debug HTML if Recent Matches fails


# ════════════════════════════════════════════════
#  DRIVER  (single reusable instance)
# ════════════════════════════════════════════════
def get_driver(headless: bool = True) -> webdriver.Firefox:
    opts = Options()
    if headless:
        opts.add_argument("--headless")
    opts.set_preference("dom.webnotifications.enabled", False)
    opts.set_preference("permissions.default.image", 2)          # skip images → faster
    opts.set_preference(
        "general.useragent.override",
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:124.0) Gecko/20100101 Firefox/124.0"
    )
    svc    = Service(GeckoDriverManager().install())
    driver = webdriver.Firefox(service=svc, options=opts)
    driver.set_window_size(1440, 900)
    return driver


# ════════════════════════════════════════════════
#  PAGE HELPERS
# ════════════════════════════════════════════════
def scroll_full_page(driver):
    height = driver.execute_script("return document.body.scrollHeight")
    pos = 0
    while pos < height:
        pos += 900
        driver.execute_script(f"window.scrollTo(0, {pos});")
        time.sleep(0.25)
        height = driver.execute_script("return document.body.scrollHeight")
    driver.execute_script("window.scrollTo(0, 0);")
    time.sleep(SCROLL_PAUSE)


def find_all_cards(driver):
    """
    Match ALL content cards regardless of border-radius variant.
    ESPNcricinfo uses ds-rounded-xl for stats/records and
    ds-rounded-l for recent matches — we match the shared prefix only.
    """
    return driver.find_elements(
        By.CSS_SELECTOR,
        "div.ds-w-full.ds-bg-fill-content-prime.ds-overflow-hidden"
    )


def get_heading(card) -> str:
    for sel in ["h2.ds-text-title-xs", "h2.ds-text-title-s", "h2"]:
        try:
            txt = card.find_element(By.CSS_SELECTOR, sel).text.strip()
            if txt:
                return txt
        except Exception:
            continue
    return ""


def parse_table(table, grab_url=False) -> list:
    headers = [
        th.text.strip()
        for th in table.find_elements(By.CSS_SELECTOR, "thead th")
        if th.text.strip()
    ]
    rows = []
    for tr in table.find_elements(By.CSS_SELECTOR, "tbody tr"):
        tds   = tr.find_elements(By.TAG_NAME, "td")
        cells = [td.text.strip() for td in tds]
        if not any(cells):
            continue
        row = dict(zip(headers, cells)) if headers else {"cells": cells}
        if grab_url:
            try:
                row["scorecard_url"] = (
                    tds[0].find_element(By.TAG_NAME, "a").get_attribute("href") or ""
                )
            except Exception:
                row["scorecard_url"] = ""
        rows.append(row)
    return rows


# ════════════════════════════════════════════════
#  SCRAPER SECTIONS
# ════════════════════════════════════════════════
def scrape_player_info(driver) -> dict:
    info = {}

    for sel in ["h1.ds-text-title-l", "h1.ds-text-title-m", "h1"]:
        try:
            name = driver.find_element(By.CSS_SELECTOR, sel).text.strip()
            if name:
                info["name"] = name
                break
        except Exception:
            continue

    try:
        info["country_role"] = driver.find_element(
            By.CSS_SELECTOR, "div.ds-text-compact-s"
        ).text.strip()
    except Exception:
        pass

    try:
        info["career_span"] = driver.find_element(
            By.XPATH, "//*[contains(text(),'INTL CAREER')]"
        ).text.strip()
    except Exception:
        pass

    grid_cells = driver.find_elements(
        By.CSS_SELECTOR,
        "div.ds-grid.lg\\:ds-grid-cols-3.ds-grid-cols-2.ds-gap-4.ds-mb-8 > div"
    )
    for cell in grid_cells:
        try:
            label = cell.find_element(
                By.CSS_SELECTOR,
                "p.ds-text-tight-m.ds-font-regular.ds-uppercase"
            ).text.strip()
            value = cell.find_element(
                By.CSS_SELECTOR,
                "span.ds-text-title-s.ds-font-semi-bold p"
            ).text.strip()
            if label and value:
                key = label.lower().replace(" ", "_").replace("/", "_")
                info[key] = value
        except Exception:
            continue

    try:
        teams = [
            el.text.strip()
            for el in driver.find_elements(By.CSS_SELECTOR, "a.ds-text-compact-s.ds-font-bold")
            if el.text.strip()
        ]
        if teams:
            info["teams"] = teams
    except Exception:
        pass

    return info


def scrape_stats_card(card) -> dict:
    result = {}
    sub_heads = [
        el.text.strip()
        for el in card.find_elements(
            By.CSS_SELECTOR,
            "p.ds-text-tight-s.ds-font-bold.ds-uppercase, "
            "p.ds-text-tight-m.ds-font-bold.ds-uppercase"
        )
        if el.text.strip()
    ]
    for idx, tbl in enumerate(card.find_elements(By.TAG_NAME, "table")):
        key  = sub_heads[idx] if idx < len(sub_heads) else f"section_{idx + 1}"
        rows = parse_table(tbl)
        if rows:
            result[key] = rows
    return result


def scrape_career_stats(driver) -> dict:
    for card in find_all_cards(driver):
        if "Career Stats" in get_heading(card):
            return {"heading": get_heading(card), **scrape_stats_card(card)}
    return {}


def scrape_t20_stats(driver) -> dict:
    for card in find_all_cards(driver):
        if "T20 Stats" in get_heading(card):
            return {"heading": get_heading(card), **scrape_stats_card(card)}
    return {}


def scrape_records(driver) -> dict:
    for card in find_all_cards(driver):
        heading = get_heading(card)
        if "Records of" not in heading:
            continue
        records = []
        for a_el in card.find_elements(By.CSS_SELECTOR, "a[href*='/records/']"):
            try:
                texts = [
                    p.text.strip()
                    for p in a_el.find_elements(By.TAG_NAME, "p")
                    if p.text.strip()
                ]
                rank = ""
                try:
                    rank = a_el.find_element(
                        By.CSS_SELECTOR, "div > div:first-child"
                    ).text.strip()
                except Exception:
                    pass
                records.append({
                    "rank":        rank,
                    "record":      texts[0] if texts else "",
                    "competition": texts[1] if len(texts) > 1 else "",
                    "url":         a_el.get_attribute("href") or ""
                })
            except Exception:
                continue
        return {"heading": heading, "records": records}
    return {}


def scrape_recent_matches(driver, player_slug: str = "") -> dict:
    """
    KEY FIX: Uses find_all_cards() which matches ds-rounded-l cards
    (Recent Matches) in addition to ds-rounded-xl cards (stats, records).
    4 fallback strategies ensure data is captured regardless of render mode.
    """
    FALLBACK_COLS = ["Match", "Bat", "Wkt", "Date", "Ground", "Format"]

    target = None
    for card in find_all_cards(driver):
        if "Recent Matches" in get_heading(card):
            target = card
            break

    if target is None:
        return {"heading": "Recent Matches", "matches": []}

    heading = get_heading(target)
    matches = []

    # Strategy A: direct <table>
    tables = target.find_elements(By.TAG_NAME, "table")
    if tables:
        matches = parse_table(tables[0], grab_url=True)
        if matches:
            return {"heading": heading, "matches": matches}

    # Strategy B: table inside scroll wrappers
    for sel in [
        "div.ds-overflow-x-auto table",
        "div.ds-scrollbar-hide table",
        "div.ds-overflow-x-auto.ds-scrollbar-hide table",
        "div.ds-p-0 table",
    ]:
        try:
            tbl     = target.find_element(By.CSS_SELECTOR, sel)
            matches = parse_table(tbl, grab_url=True)
            if matches:
                return {"heading": heading, "matches": matches}
        except Exception:
            continue

    # Strategy C: div-grid rows
    for wrapper_sel in ["div.ds-overflow-x-auto", "div.ds-scrollbar-hide", "div.ds-p-0"]:
        try:
            wrapper  = target.find_element(By.CSS_SELECTOR, wrapper_sel)
            row_divs = wrapper.find_elements(By.XPATH, "div")
            col_hdrs = []
            for row_div in row_divs:
                cells = [
                    el.text.strip()
                    for el in row_div.find_elements(By.XPATH, "./*")
                    if el.text.strip()
                ]
                if not cells:
                    continue
                if not col_hdrs:
                    col_hdrs = cells
                else:
                    matches.append(dict(zip(col_hdrs, cells)))
            if matches:
                return {"heading": heading, "matches": matches}
        except Exception:
            continue

    # Strategy D: raw text parse
    raw_lines = [l.strip() for l in target.text.splitlines() if l.strip()]
    hdr_start = next((i for i, l in enumerate(raw_lines) if l == "Match"), None)
    if hdr_start is not None:
        hdrs = []
        for line in raw_lines[hdr_start:]:
            if line in FALLBACK_COLS:
                hdrs.append(line)
            else:
                break
        hdrs       = hdrs or FALLBACK_COLS
        data_lines = raw_lines[hdr_start + len(hdrs):]
        n          = len(hdrs)
        for i in range(0, len(data_lines) - n + 1, n):
            chunk = data_lines[i: i + n]
            if "View more" in chunk or not any(chunk):
                continue
            matches.append(dict(zip(hdrs, chunk)))
        if matches:
            return {"heading": heading, "matches": matches}

    # Save debug HTML if all fail
    if DEBUG_HTML and player_slug:
        dbg = CACHE_DIR / f"{player_slug}_recent_debug.html"
        dbg.write_text(target.get_attribute("outerHTML"), encoding="utf-8")

    return {"heading": heading, "matches": []}


# ════════════════════════════════════════════════
#  SINGLE PLAYER SCRAPE
# ════════════════════════════════════════════════
def scrape_one_player(driver, url: str) -> dict:
    slug = url.rstrip("/").split("/")[-1]

    driver.get(url)
    WebDriverWait(driver, 25).until(
        EC.presence_of_element_located((By.ID, "main-container"))
    )
    time.sleep(PAGE_WAIT)
    scroll_full_page(driver)
    time.sleep(PAGE_WAIT)

    return {
        "source_url":     url,
        "scraped_at":     datetime.utcnow().isoformat() + "Z",
        "player_info":    scrape_player_info(driver),
        "career_stats":   scrape_career_stats(driver),
        "t20_stats":      scrape_t20_stats(driver),
        "records":        scrape_records(driver),
        "recent_matches": scrape_recent_matches(driver, slug),
    }


# ════════════════════════════════════════════════
#  PROGRESS DISPLAY
# ════════════════════════════════════════════════
def print_progress(current, total, player_name, start_time, failed):
    done     = current
    pct      = done / total * 100
    elapsed  = time.time() - start_time
    avg_time = elapsed / done if done > 0 else 0
    eta_secs = avg_time * (total - done)
    eta      = str(timedelta(seconds=int(eta_secs)))

    bar_len  = 30
    filled   = int(bar_len * done / total)
    bar      = "█" * filled + "░" * (bar_len - filled)

    print(
        f"\r[{bar}] {done}/{total} ({pct:.0f}%)  "
        f"| Now: {player_name[:28]:<28}  "
        f"| Failed: {failed}  "
        f"| ETA: {eta}   ",
        end="", flush=True
    )


# ════════════════════════════════════════════════
#  BULK SCRAPER
# ════════════════════════════════════════════════
def bulk_scrape(csv_path: str, headless: bool, delay: int, fresh: bool):
    CACHE_DIR.mkdir(exist_ok=True)

    # Load URLs from CSV
    urls = []
    with open(csv_path, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        col = reader.fieldnames[0]          # auto-detect column name
        for row in reader:
            link = row[col].strip()
            if link:
                urls.append(link)

    total = len(urls)
    print(f"\n{'='*60}")
    print(f"  ESPNcricinfo Bulk Scraper")
    print(f"  Players to scrape : {total}")
    print(f"  Cache directory   : {CACHE_DIR.resolve()}")
    print(f"  Output file       : {OUTPUT_JSON.resolve()}")
    print(f"  Delay between req : {delay}s")
    print(f"  Headless          : {headless}")
    print(f"  Fresh run         : {fresh}")
    print(f"{'='*60}\n")

    failed_log   = []
    start_time   = time.time()
    driver       = None

    try:
        driver = get_driver(headless)

        for idx, url in enumerate(urls, start=1):
            slug         = url.rstrip("/").split("/")[-1]
            cache_file   = CACHE_DIR / f"{slug}.json"
            player_name  = slug.rsplit("-", 1)[0].replace("-", " ").title()

            print_progress(idx - 1, total, player_name, start_time, len(failed_log))

            # ── Resume: skip already cached ─────────────────────────────
            if not fresh and cache_file.exists():
                print(f"\n  [SKIP] {player_name} (cached)")
                continue

            # ── Scrape ──────────────────────────────────────────────────
            try:
                data = scrape_one_player(driver, url)

                # Save individual cache file
                cache_file.write_text(
                    json.dumps(data, indent=2, ensure_ascii=False),
                    encoding="utf-8"
                )
                print(f"\n  [OK]   {data['player_info'].get('name', player_name)}"
                      f"  |  Recent: {len(data['recent_matches'].get('matches', []))} matches")

            except Exception as e:
                err_msg = str(e).splitlines()[0][:120]
                failed_log.append({"url": url, "slug": slug, "error": err_msg})
                print(f"\n  [FAIL] {player_name}  →  {err_msg}")

                # Try to recover browser
                try:
                    driver.quit()
                except Exception:
                    pass
                time.sleep(3)
                driver = get_driver(headless)

            # Polite delay
            if idx < total:
                time.sleep(delay)

    finally:
        if driver:
            try:
                driver.quit()
            except Exception:
                pass

    # ── Merge all cached JSONs into one file ─────────────────────────────
    print(f"\n\n{'='*60}")
    print("  Merging individual files → all_players.json …")

    all_players = []
    for url in urls:
        slug       = url.rstrip("/").split("/")[-1]
        cache_file = CACHE_DIR / f"{slug}.json"
        if cache_file.exists():
            try:
                data = json.loads(cache_file.read_text(encoding="utf-8"))
                all_players.append(data)
            except Exception:
                pass

    OUTPUT_JSON.write_text(
        json.dumps(all_players, indent=2, ensure_ascii=False),
        encoding="utf-8"
    )

    # ── Write failed log ─────────────────────────────────────────────────
    if failed_log:
        with open(FAILED_CSV, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=["url", "slug", "error"])
            writer.writeheader()
            writer.writerows(failed_log)

    # ── Summary ──────────────────────────────────────────────────────────
    elapsed   = time.time() - start_time
    succeeded = len(all_players)
    failed    = len(failed_log)

    print(f"\n{'='*60}")
    print(f"  ✓ Completed in {str(timedelta(seconds=int(elapsed)))}")
    print(f"  ✓ Scraped     : {succeeded} / {total} players")
    print(f"  ✗ Failed      : {failed} players")
    if failed:
        print(f"  ✗ See         : {FAILED_CSV.resolve()}")
    print(f"  Output        : {OUTPUT_JSON.resolve()}  "
          f"({OUTPUT_JSON.stat().st_size / 1024:.1f} KB)")
    print(f"{'='*60}\n")

    return all_players


# ════════════════════════════════════════════════
#  ENTRY POINT
# ════════════════════════════════════════════════
def parse_args():
    p = argparse.ArgumentParser(description="ESPNcricinfo Bulk Scraper")
    p.add_argument("csv", nargs="?", default=DEFAULT_CSV,
                   help="Path to CSV file with player_link column")
    p.add_argument("--no-headless", action="store_true",
                   help="Show Firefox browser window")
    p.add_argument("--delay", type=int, default=DELAY_BETWEEN,
                   help=f"Seconds between requests (default: {DELAY_BETWEEN})")
    p.add_argument("--fresh", action="store_true",
                   help="Ignore cache, re-scrape all players")
    return p.parse_args()


def main():
    args = parse_args()
    bulk_scrape(
        csv_path = args.csv,
        headless = not args.no_headless,
        delay    = args.delay,
        fresh    = args.fresh,
    )


if __name__ == "__main__":
    main()