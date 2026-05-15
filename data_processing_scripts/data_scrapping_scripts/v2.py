"""
ESPNcricinfo Player Profile Scraper  ─  v3 (fully fixed)
=========================================================
Scrapes:
  1. Player Info          (name, born, age, role, education …)
  2. Career Stats         (Batting & Fielding + Bowling, all formats)
  3. T20 Stats            (tournament-wise Batting & Bowling)
  4. Records              (milestone records with rank + competition)
  5. Recent Matches       (Match | Bat | Wkt | Date | Ground | Format)

Browser : Firefox (headless) via GeckoDriver + Selenium
Output  : <url-slug>.json   e.g.  jos-buttler-308967.json

Install :
    pip install selenium webdriver-manager

Run     :
    python espncricinfo_scraper.py
    python espncricinfo_scraper.py https://www.espncricinfo.com/cricketers/virat-kohli-253802
"""

import json
import sys
import time
from pathlib import Path

from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.firefox.options import Options
from selenium.webdriver.firefox.service import Service
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from webdriver_manager.firefox import GeckoDriverManager


# ════════════════════════════════════════════════
#  CONFIG
# ════════════════════════════════════════════════
DEFAULT_URL  = "https://www.espncricinfo.com/cricketers/jos-buttler-308967"
HEADLESS     = True    # False → watch Firefox open live
PAGE_WAIT    = 10      # seconds after load for JS to hydrate
SCROLL_PAUSE = 1.0     # seconds between scroll steps
DEBUG        = True    # True → save debug HTML if Recent Matches fails


# ════════════════════════════════════════════════
#  DRIVER
# ════════════════════════════════════════════════
def get_driver() -> webdriver.Firefox:
    opts = Options()
    if HEADLESS:
        opts.add_argument("--headless")
    opts.set_preference("dom.webnotifications.enabled", False)
    opts.set_preference("permissions.default.image", 2)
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
    """Scroll gradually so lazy-loaded sections render."""
    height = driver.execute_script("return document.body.scrollHeight")
    pos = 0
    while pos < height:
        pos += 900
        driver.execute_script(f"window.scrollTo(0, {pos});")
        time.sleep(0.3)
        height = driver.execute_script("return document.body.scrollHeight")
    driver.execute_script("window.scrollTo(0, 0);")
    time.sleep(SCROLL_PAUSE)


def find_all_section_cards(driver):
    """
    Return every white rounded card on the page.
    ESPNcricinfo uses TWO card class variations:
      ds-rounded-xl  →  career stats, T20 stats, records
      ds-rounded-l   →  recent matches, debut/last matches
    We match on the shared part: ds-w-full.ds-bg-fill-content-prime.ds-overflow-hidden
    """
    return driver.find_elements(
        By.CSS_SELECTOR,
        "div.ds-w-full.ds-bg-fill-content-prime.ds-overflow-hidden"
    )


def get_card_heading(card) -> str:
    """Try every heading selector used across different card types."""
    for sel in ["h2.ds-text-title-xs", "h2.ds-text-title-s", "h2"]:
        try:
            txt = card.find_element(By.CSS_SELECTOR, sel).text.strip()
            if txt:
                return txt
        except Exception:
            continue
    return ""


def parse_html_table(table, grab_url=False) -> list:
    """Parse a <table> into a list of dicts. Optionally grab scorecard href."""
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
#  1. PLAYER INFO
# ════════════════════════════════════════════════
def scrape_player_info(driver) -> dict:
    info = {}

    # Name
    for sel in ["h1.ds-text-title-l", "h1.ds-text-title-m", "h1"]:
        try:
            name = driver.find_element(By.CSS_SELECTOR, sel).text.strip()
            if name:
                info["name"] = name
                break
        except Exception:
            continue

    # Country + role line  (e.g. "England | Wicketkeeper Batter")
    try:
        info["country_role"] = driver.find_element(
            By.CSS_SELECTOR, "div.ds-text-compact-s"
        ).text.strip()
    except Exception:
        pass

    # Career span  (e.g. "INTL CAREER: 2011 - 2026")
    try:
        info["career_span"] = driver.find_element(
            By.XPATH, "//*[contains(text(),'INTL CAREER')]"
        ).text.strip()
    except Exception:
        pass

    # Bio grid cells
    # label → p.ds-text-tight-m.ds-font-regular.ds-uppercase
    # value → span.ds-text-title-s.ds-font-semi-bold > p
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

    # Teams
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


# ════════════════════════════════════════════════
#  2. CAREER STATS
# ════════════════════════════════════════════════
def scrape_stats_card(card) -> dict:
    """Parse a stats card that contains one or more <table> elements."""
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
    tables = card.find_elements(By.TAG_NAME, "table")
    for idx, tbl in enumerate(tables):
        key  = sub_heads[idx] if idx < len(sub_heads) else f"section_{idx + 1}"
        rows = parse_html_table(tbl)
        if rows:
            result[key] = rows
    return result


def scrape_career_stats(driver) -> dict:
    for card in find_all_section_cards(driver):
        if "Career Stats" in get_card_heading(card):
            return {"heading": get_card_heading(card), **scrape_stats_card(card)}
    return {}


def scrape_t20_stats(driver) -> dict:
    for card in find_all_section_cards(driver):
        if "T20 Stats" in get_card_heading(card):
            return {"heading": get_card_heading(card), **scrape_stats_card(card)}
    return {}


# ════════════════════════════════════════════════
#  4. RECORDS
# ════════════════════════════════════════════════
def scrape_records(driver) -> dict:
    for card in find_all_section_cards(driver):
        heading = get_card_heading(card)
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
                    "record":      texts[0] if len(texts) > 0 else "",
                    "competition": texts[1] if len(texts) > 1 else "",
                    "url":         a_el.get_attribute("href") or ""
                })
            except Exception:
                continue
        return {"heading": heading, "records": records}
    return {}


# ════════════════════════════════════════════════
#  5. RECENT MATCHES  ← THE KEY FIX
# ════════════════════════════════════════════════
def scrape_recent_matches(driver) -> dict:
    """
    ROOT CAUSE OF PREVIOUS FAILURE
    ───────────────────────────────
    The old code used section_cards() which only matched:
        div.ds-w-full.ds-bg-fill-content-prime.ds-overflow-hidden
            .ds-rounded-xl.ds-border.ds-border-line.ds-mb-4

    The Recent Matches card uses  ds-rounded-l  (NOT ds-rounded-xl)
    so it was NEVER matched. This version uses find_all_section_cards()
    which matches on the common prefix only, catching both variants.

    CARD STRUCTURE  (from your DevTools screenshot):
    ─────────────────────────────────────────────────
    div.ds-w-full.ds-bg-fill-content-prime.ds-overflow-hidden
      div.ds-flex.ds-px-4.ds-border-b.ds-border-line.ds-py-3
        div.ds-flex.ds-flex-col.ds-grow.ds-justify-center
          h2  "Recent Matches of Jos Buttler"
      div.ds-p-0
        div.ds-overflow-x-auto.ds-scrollbar-hide
          table
            thead > tr > th  (Match, Bat, Wkt, Date, Ground, Format)
            tbody > tr > td  (one <tr> per match)
    """
    FALLBACK_COLS = ["Match", "Bat", "Wkt", "Date", "Ground", "Format"]

    # ── Locate the card ───────────────────────────────────────────────────
    target_card = None
    for card in find_all_section_cards(driver):
        if "Recent Matches" in get_card_heading(card):
            target_card = card
            break

    if target_card is None:
        print("[!] Recent Matches card NOT found on page.")
        return {"heading": "Recent Matches", "matches": []}

    heading = get_card_heading(target_card)
    matches = []

    # ── Strategy A: <table> directly inside card ──────────────────────────
    tables = target_card.find_elements(By.TAG_NAME, "table")
    if tables:
        print(f"    [A] {len(tables)} table(s) found in card.")
        matches = parse_html_table(tables[0], grab_url=True)
        if matches:
            return _recent_ok(heading, matches, "A")

    # ── Strategy B: table inside scroll wrappers ──────────────────────────
    for sel in [
        "div.ds-overflow-x-auto table",
        "div.ds-scrollbar-hide table",
        "div.ds-overflow-x-auto.ds-scrollbar-hide table",
        "div.ds-p-0 table",
    ]:
        try:
            tbl     = target_card.find_element(By.CSS_SELECTOR, sel)
            matches = parse_html_table(tbl, grab_url=True)
            if matches:
                return _recent_ok(heading, matches, f"B ({sel})")
        except Exception:
            continue

    # ── Strategy C: div-grid rows (no <table> tag) ────────────────────────
    print("    [C] No <table>; trying div-grid rows …")
    for wrapper_sel in ["div.ds-overflow-x-auto", "div.ds-scrollbar-hide", "div.ds-p-0"]:
        try:
            wrapper  = target_card.find_element(By.CSS_SELECTOR, wrapper_sel)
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
                return _recent_ok(heading, matches, f"C ({wrapper_sel})")
        except Exception:
            continue

    # ── Strategy D: raw card.text line-by-line parse ──────────────────────
    print("    [D] Trying raw text parse …")
    raw_lines = [l.strip() for l in target_card.text.splitlines() if l.strip()]
    hdr_start = next(
        (i for i, l in enumerate(raw_lines) if l == "Match"), None
    )
    if hdr_start is not None:
        # Collect column names (one per line, known set)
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
            return _recent_ok(heading, matches, "D")

    # ── All strategies failed → save debug HTML ───────────────────────────
    if DEBUG:
        p = Path("recent_matches_debug.html")
        p.write_text(target_card.get_attribute("outerHTML"), encoding="utf-8")
        print(f"[!] All strategies failed. Debug HTML → {p.resolve()}")
        print("[!] Share recent_matches_debug.html for a precise fix.")

    return {"heading": heading, "matches": []}


def _recent_ok(heading, matches, strategy):
    print(f"    ✓  Strategy {strategy}: captured {len(matches)} rows.")
    return {"heading": heading, "matches": matches}


# ════════════════════════════════════════════════
#  ORCHESTRATOR
# ════════════════════════════════════════════════
def scrape_player(url: str) -> dict:
    driver = get_driver()
    data   = {"source_url": url}
    try:
        print(f"\n[1/7] Opening → {url}")
        driver.get(url)

        print("[2/7] Waiting for main-container …")
        WebDriverWait(driver, 25).until(
            EC.presence_of_element_located((By.ID, "main-container"))
        )
        time.sleep(PAGE_WAIT)

        print("[3/7] Scrolling full page …")
        scroll_full_page(driver)
        time.sleep(PAGE_WAIT)

        print("[4/7] Player info …")
        data["player_info"] = scrape_player_info(driver)

        print("[5/7] Career stats …")
        data["career_stats"] = scrape_career_stats(driver)

        print("[6/7] T20 stats …")
        data["t20_stats"] = scrape_t20_stats(driver)

        print("[6b]  Records …")
        data["records"] = scrape_records(driver)

        print("[7/7] Recent matches …")
        data["recent_matches"] = scrape_recent_matches(driver)

    finally:
        driver.quit()

    return data


def post_process(data: dict) -> dict:
    """Add a _summary block at the top for quick inspection."""
    pi      = data.get("player_info", {})
    cs      = data.get("career_stats", {})
    batting = cs.get("BATTING & FIELDING", cs.get("section_1", []))
    rm      = data.get("recent_matches", {})
    rec     = data.get("records", {})

    data["_summary"] = {
        "player":               pi.get("name", ""),
        "country_role":         pi.get("country_role", ""),
        "career_span":          pi.get("career_span", ""),
        "career_formats":       [r.get("Format", "") for r in batting if r.get("Format")],
        "recent_matches_count": len(rm.get("matches", [])),
        "records_count":        len(rec.get("records", [])),
    }
    return data


# ════════════════════════════════════════════════
#  ENTRY POINT
# ════════════════════════════════════════════════
def main():
    url    = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_URL
    result = scrape_player(url)
    result = post_process(result)

    slug     = url.rstrip("/").split("/")[-1]
    out_path = Path(f"{slug}.json")

    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(result, f, indent=2, ensure_ascii=False)

    s = result["_summary"]
    print(f"\n{'='*55}")
    print(f"  ✓  Saved  →  {out_path.resolve()}")
    print(f"{'='*55}")
    print(f"  Player          : {s['player']}")
    print(f"  Career formats  : {s['career_formats']}")
    print(f"  Recent matches  : {s['recent_matches_count']} rows")
    print(f"  Records         : {s['records_count']} entries")
    print(f"{'='*55}\n")


if __name__ == "__main__":
    main()