"""
ESPNcricinfo Player Profile Scraper
====================================
Scrapes: Player Info, Career Stats, T20 Stats, Records, Recent Matches
Browser : Firefox (via GeckoDriver) + Selenium
Output  : JSON file  →  <player_name>_cricinfo.json

Usage:
    pip install selenium webdriver-manager
    python espncricinfo_scraper.py
    # or pass a URL as argument:
    python espncricinfo_scraper.py https://www.espncricinfo.com/cricketers/virat-kohli-253802
"""

import json
import sys
import time
import re
from pathlib import Path

from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.firefox.options import Options
from selenium.webdriver.firefox.service import Service
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from webdriver_manager.firefox import GeckoDriverManager


# ─────────────────────────────────────────────
#  CONFIG
# ─────────────────────────────────────────────
DEFAULT_URL = "https://www.espncricinfo.com/cricketers/jos-buttler-308967"
HEADLESS     = True          # Set False to watch the browser
PAGE_WAIT    = 8             # seconds to let JS render
SCROLL_PAUSE = 1.5           # seconds between scrolls


# ─────────────────────────────────────────────
#  DRIVER SETUP
# ─────────────────────────────────────────────
def get_driver(headless: bool = True) -> webdriver.Firefox:
    options = Options()
    if headless:
        options.add_argument("--headless")
    options.set_preference("dom.webnotifications.enabled", False)
    options.set_preference("permissions.default.image", 2)   # block images → faster

    # Spoof a real browser user-agent
    options.set_preference(
        "general.useragent.override",
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:124.0) Gecko/20100101 Firefox/124.0"
    )

    service = Service(GeckoDriverManager().install())
    driver  = webdriver.Firefox(service=service, options=options)
    driver.set_window_size(1400, 900)
    return driver


# ─────────────────────────────────────────────
#  HELPERS
# ─────────────────────────────────────────────
def scroll_full_page(driver):
    """Scroll to bottom gradually so lazy-loaded content renders."""
    total = driver.execute_script("return document.body.scrollHeight")
    step  = 800
    pos   = 0
    while pos < total:
        pos += step
        driver.execute_script(f"window.scrollTo(0, {pos});")
        time.sleep(0.3)
    # scroll back up
    driver.execute_script("window.scrollTo(0, 0);")
    time.sleep(SCROLL_PAUSE)


def safe_text(el) -> str:
    try:
        return el.text.strip()
    except Exception:
        return ""


def section_cards(driver):
    """
    Return all major content cards on the page.
    Selector matches every white rounded card:
        div.ds-w-full.ds-bg-fill-content-prime.ds-overflow-hidden
            .ds-rounded-xl.ds-border.ds-border-line.ds-mb-4
    """
    return driver.find_elements(
        By.CSS_SELECTOR,
        "div.ds-w-full.ds-bg-fill-content-prime.ds-overflow-hidden"
        ".ds-rounded-xl.ds-border.ds-border-line.ds-mb-4"
    )


def card_heading(card) -> str:
    try:
        return card.find_element(
            By.CSS_SELECTOR,
            "h2.ds-text-title-xs"
        ).text.strip()
    except Exception:
        return ""


# ─────────────────────────────────────────────
#  1. PLAYER PROFILE INFO
# ─────────────────────────────────────────────
def scrape_player_info(driver) -> dict:
    """
    Grid of label/value pairs:
      label → p.ds-text-tight-m.ds-font-regular.ds-uppercase.ds-text-typo-mid3
      value → span.ds-text-title-s.ds-font-semi-bold.ds-text-typo p
    """
    info = {}

    # Player name & role from header
    try:
        info["name"] = driver.find_element(
            By.CSS_SELECTOR, "h1.ds-text-title-l"
        ).text.strip()
    except Exception:
        try:
            info["name"] = driver.find_element(
                By.CSS_SELECTOR, "div.ds-flex h1"
            ).text.strip()
        except Exception:
            pass

    try:
        info["role_country"] = driver.find_element(
            By.CSS_SELECTOR, "div.ds-text-compact-s"
        ).text.strip()
    except Exception:
        pass

    try:
        info["career_span"] = driver.find_element(
            By.XPATH,
            "//*[contains(text(),'INTL CAREER')]"
        ).text.strip()
    except Exception:
        pass

    # Bio grid items
    grid_cells = driver.find_elements(
        By.CSS_SELECTOR,
        "div.ds-grid.lg\\:ds-grid-cols-3.ds-grid-cols-2.ds-gap-4.ds-mb-8 div"
    )

    for cell in grid_cells:
        try:
            label = cell.find_element(
                By.CSS_SELECTOR,
                "p.ds-text-tight-m.ds-font-regular.ds-uppercase.ds-text-typo-mid3"
            ).text.strip()
            value = cell.find_element(
                By.CSS_SELECTOR,
                "span.ds-text-title-s.ds-font-semi-bold p"
            ).text.strip()
            if label and value:
                info[label.lower().replace(" ", "_")] = value
        except Exception:
            continue

    # Teams
    try:
        team_els = driver.find_elements(
            By.CSS_SELECTOR,
            "a.ds-text-compact-s.ds-font-bold"
        )
        info["teams"] = [t.text.strip() for t in team_els if t.text.strip()]
    except Exception:
        pass

    return info


# ─────────────────────────────────────────────
#  2. PARSE A STATS TABLE  (Career / T20 etc.)
# ─────────────────────────────────────────────
def parse_stats_table(card) -> dict:
    """
    Inside a card, each sub-section (BATTING & FIELDING / BOWLING)
    is preceded by a <p> label and followed by a table whose rows are
    built from divs.  We read the visible text rows.
    """
    result = {}

    # Try to find sub-headings (e.g. "BATTING & FIELDING", "BOWLING")
    sub_heads = card.find_elements(
        By.CSS_SELECTOR,
        "p.ds-text-tight-s.ds-font-bold.ds-uppercase"
    )

    # Collect all <table> elements inside this card
    tables = card.find_elements(By.CSS_SELECTOR, "table")

    if tables:
        # Standard HTML tables
        for idx, table in enumerate(tables):
            # Determine section name
            section_name = "section_" + str(idx + 1)
            if idx < len(sub_heads):
                section_name = sub_heads[idx].text.strip()

            headers = [
                th.text.strip()
                for th in table.find_elements(By.CSS_SELECTOR, "thead th")
                if th.text.strip()
            ]
            rows = []
            for tr in table.find_elements(By.CSS_SELECTOR, "tbody tr"):
                cells = [td.text.strip() for td in tr.find_elements(By.CSS_SELECTOR, "td")]
                if any(cells):
                    if headers:
                        rows.append(dict(zip(headers, cells)))
                    else:
                        rows.append(cells)
            if rows:
                result[section_name] = rows
    else:
        # ESPNcricinfo sometimes renders tables as div grids
        # Each row is a div with equal number of child spans/ps
        rows_raw = card.find_elements(
            By.CSS_SELECTOR,
            "div.ds-overflow-x-auto div[class*='ds-grid']"
        )
        if rows_raw:
            all_rows = []
            for row_div in rows_raw:
                cells = [c.text.strip() for c in row_div.find_elements(By.XPATH, "./*")]
                if any(cells):
                    all_rows.append(cells)
            if all_rows:
                result["rows"] = all_rows

    return result


# ─────────────────────────────────────────────
#  3. CAREER STATS  (Overview tab default)
# ─────────────────────────────────────────────
def scrape_career_stats(driver) -> dict:
    """
    The Career Stats card heading = 'Jos Buttler Career Stats'
    (or '<Name> Career Stats').
    Contains BATTING & FIELDING and BOWLING sub-sections.
    """
    for card in section_cards(driver):
        heading = card_heading(card)
        if "Career Stats" in heading:
            return {"heading": heading, **parse_stats_table(card)}
    return {}


# ─────────────────────────────────────────────
#  4. T20 STATS
# ─────────────────────────────────────────────
def scrape_t20_stats(driver) -> dict:
    for card in section_cards(driver):
        heading = card_heading(card)
        if "T20 Stats" in heading:
            return {"heading": heading, **parse_stats_table(card)}
    return {}


# ─────────────────────────────────────────────
#  5. RECORDS
# ─────────────────────────────────────────────
def scrape_records(driver) -> dict:
    """
    Records card: heading = 'Records of <Name>'
    Each record is a div.ds-p-4 containing:
      rank badge, record text, competition
    """
    for card in section_cards(driver):
        heading = card_heading(card)
        if "Records of" in heading:
            records = []
            record_rows = card.find_elements(
                By.CSS_SELECTOR, "a[href*='/records/']"
            )
            for row in record_rows:
                try:
                    # rank badge text (1st, 2nd, ...)
                    rank = ""
                    try:
                        rank = row.find_element(
                            By.CSS_SELECTOR, "div.ds-p-4 > div:first-child"
                        ).text.strip()
                    except Exception:
                        pass

                    texts = [p.text.strip() for p in row.find_elements(By.TAG_NAME, "p") if p.text.strip()]
                    if texts:
                        records.append({
                            "rank":        rank,
                            "record":      texts[0] if len(texts) > 0 else "",
                            "competition": texts[1] if len(texts) > 1 else "",
                        })
                except Exception:
                    continue

            # Fallback: grab all text blocks inside the card
            if not records:
                items = card.find_elements(By.CSS_SELECTOR, "div.ds-p-4")
                for item in items:
                    txt = item.text.strip()
                    if txt:
                        records.append({"text": txt})

            return {"heading": heading, "records": records}
    return {}


# ─────────────────────────────────────────────
#  6. RECENT MATCHES
# ─────────────────────────────────────────────
def scrape_recent_matches(driver) -> dict:
    """
    'Recent Matches of <Name>' card.
    Columns: Match | Bat | Wkt | Date | Ground | Format
    Rows are inside div.ds-overflow-x-auto table or div grid.
    """
    for card in section_cards(driver):
        heading = card_heading(card)
        if "Recent Matches" in heading:
            matches = []
            tables = card.find_elements(By.CSS_SELECTOR, "table")
            if tables:
                tbl = tables[0]
                headers = [
                    th.text.strip()
                    for th in tbl.find_elements(By.CSS_SELECTOR, "thead th")
                    if th.text.strip()
                ]
                for tr in tbl.find_elements(By.CSS_SELECTOR, "tbody tr"):
                    cells = [td.text.strip() for td in tr.find_elements(By.TAG_NAME, "td")]
                    if any(cells):
                        if headers:
                            matches.append(dict(zip(headers, cells)))
                        else:
                            matches.append(cells)
            else:
                # div-based rows
                rows = card.find_elements(
                    By.CSS_SELECTOR,
                    "div.ds-overflow-x-auto > div > div"
                )
                col_headers = []
                for i, row in enumerate(rows):
                    cols = [c.text.strip() for c in row.find_elements(By.XPATH, "./*")]
                    if i == 0:
                        col_headers = cols
                    else:
                        if any(cols):
                            if col_headers:
                                matches.append(dict(zip(col_headers, cols)))
                            else:
                                matches.append(cols)

            return {"heading": heading, "matches": matches}
    return {}


# ─────────────────────────────────────────────
#  MAIN
# ─────────────────────────────────────────────
def scrape_player(url: str) -> dict:
    driver = get_driver(HEADLESS)
    data   = {"source_url": url}

    try:
        print(f"[*] Opening: {url}")
        driver.get(url)

        # Wait for the main player section to load
        WebDriverWait(driver, 20).until(
            EC.presence_of_element_located((By.ID, "main-container"))
        )
        time.sleep(PAGE_WAIT)        # let JS hydrate

        # Scroll so lazy content loads
        print("[*] Scrolling page...")
        scroll_full_page(driver)
        time.sleep(PAGE_WAIT)

        # ── Scrape each section ──
        print("[*] Scraping player info...")
        data["player_info"] = scrape_player_info(driver)

        print("[*] Scraping career stats...")
        data["career_stats"] = scrape_career_stats(driver)

        print("[*] Scraping T20 stats...")
        data["t20_stats"] = scrape_t20_stats(driver)

        print("[*] Scraping records...")
        data["records"] = scrape_records(driver)

        print("[*] Scraping recent matches...")
        data["recent_matches"] = scrape_recent_matches(driver)

    finally:
        driver.quit()

    return data


def main():
    url = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_URL

    result = scrape_player(url)

    # Derive output filename from player name / URL slug
    slug = url.rstrip("/").split("/")[-1]
    out_path = Path(f"{slug}.json")

    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(result, f, indent=2, ensure_ascii=False)

    print(f"\n[✓] Data saved → {out_path.resolve()}")
    print(json.dumps(result, indent=2, ensure_ascii=False)[:2000], "...[truncated]")


if __name__ == "__main__":
    main()