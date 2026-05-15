"""
Cricket Match Stats Pipeline
- Reads raw JSONL file (one JSON object per line)
- Cleans and normalizes batting, bowling, fall-of-wickets data
- Extracts match info from URL
- Inserts into MySQL: matches, player_profile, batting_stats, bowling_stats
"""

import json
import re
import os
import sys
import mysql.connector
from decimal import Decimal, InvalidOperation

# ─────────────────────────────────────────────
# CONFIG  — edit before running
# ─────────────────────────────────────────────
DB_CONFIG = {
    "host":     os.getenv("DB_HOST", "localhost"),
    "port":     int(os.getenv("DB_PORT", 3306)),
    "user":     os.getenv("DB_USER", "root"),
    "password": os.getenv("DB_PASSWORD", "sql@12345"),
    "database": os.getenv("DB_NAME", "cricket_analysis"),
}

INPUT_FILE  = "mixdata.json"        # your JSONL input file
OUTPUT_FILE = "cleaned_match_stats.json"    # cleaned JSON output


# ─────────────────────────────────────────────
# STEP 1 — URL PARSING
# ─────────────────────────────────────────────

def parse_match_url(url: str) -> dict:
    """
    Extract structured match info from ESPNCricinfo URL.

    URL segment examples:
      england-vs-pakistan-final-1298179
      england-vs-sri-lanka-39th-match-group-1-1298173
      india-vs-england-2nd-semi-final-1298174
    """
    # grab the segment between the last two slashes before /full-scorecard
    match = re.search(r'/([^/]+)/full-scorecard', url)
    if not match:
        return {"team1": None, "team2": None, "match_order": None, "url_match_id": None}

    segment = match.group(1)                 # e.g. england-vs-pakistan-final-1298179

    # numeric ID at the tail
    id_match = re.search(r'-(\d+)$', segment)
    url_match_id = id_match.group(1) if id_match else None
    core = segment[:id_match.start()] if id_match else segment  # strip the id

    # detect match order token
    match_order = None
    order_patterns = [
        (r'-final$',                     "final"),
        (r'-(\d+)(?:st|nd|rd|th)-semi-final$', lambda m: f"semi-final-{m.group(1)}"),
        (r'-semi-final-(\d+)$',          lambda m: f"semi-final-{m.group(1)}"),
        (r'-(\d+)(?:st|nd|rd|th)-match', lambda m: f"{m.group(1)}th"),   # generic ordinal
    ]
    for pattern, result in order_patterns:
        m = re.search(pattern, core)
        if m:
            match_order = result(m) if callable(result) else result
            core = core[:m.start()]      # strip the match-order suffix
            break

    # team names from "teamA-vs-teamB" remainder
    vs_match = re.search(r'^(.+)-vs-(.+?)(?:-group-\d+)?$', core)
    if vs_match:
        team1 = vs_match.group(1).replace('-', ' ').title()
        team2 = vs_match.group(2).replace('-', ' ').title()
    else:
        team1 = team2 = None

    return {
        "team1":        team1,
        "team2":        team2,
        "match_order":  match_order,
        "url_match_id": url_match_id,
    }


# ─────────────────────────────────────────────
# STEP 2 — ROW-LEVEL CLEANING
# ─────────────────────────────────────────────

def safe_int(val, default=None):
    try:
        return int(val)
    except (TypeError, ValueError):
        return default

def safe_decimal(val, default=None):
    try:
        return float(Decimal(str(val)))
    except (TypeError, ValueError, InvalidOperation):
        return default


def clean_batting_row(raw: dict) -> dict | None:
    """Return a cleaned batting record or None if the row should be skipped."""
    player_name = (raw.get("player_name") or "").strip()
    if not player_name or player_name.startswith("FALL OF WICKETS"):
        return None

    return {
        "record_type":    "batting",
        "match_url":       raw["match_url"],
        "team":            raw.get("team", "").strip(),
        "player_name":     player_name,
        "player_link":     raw.get("player_link"),
        "dismissal_info":  (raw.get("") or "").strip() or None,   # blank key holds dismissal
        "runs_scored":     safe_int(raw.get("R"), 0),
        "balls_faced":     safe_int(raw.get("B"), 0),
        "minutes_played":  safe_int(raw.get("M")),
        "fours":           safe_int(raw.get("4s"), 0),
        "sixes":           safe_int(raw.get("6s"), 0),
        "strike_rate":     safe_decimal(raw.get("SR")),
    }


def clean_bowling_row(raw: dict) -> dict | None:
    player_name = (raw.get("player_name") or "").strip()
    if not player_name:
        return None

    return {
        "record_type":    "bowling",
        "match_url":       raw["match_url"],
        "team":            raw.get("team", "").strip(),
        "player_name":     player_name,
        "player_link":     raw.get("player_link"),
        "overs_bowled":    safe_decimal(raw.get("O"), 0),
        "maidens":         safe_int(raw.get("M"), 0),
        "runs_conceded":   safe_int(raw.get("R"), 0),
        "wickets_taken":   safe_int(raw.get("W"), 0),
        "economy_rate":    safe_decimal(raw.get("ECON")),
        "dot_balls":       safe_int(raw.get("0S"), 0),
        "wides":           safe_int(raw.get("WD"), 0),
        "no_balls":        safe_int(raw.get("NB"), 0),
    }


def parse_fall_of_wickets(raw_text: str, match_url: str, team: str) -> list[dict]:
    """
    Input:  "1-75 (Jos Buttler, 7.2 ov), 2-82 (Alex Hales, 9.1 ov), ..."
    Output: list of structured wicket dicts
    """
    text = raw_text.replace("FALL OF WICKETS", "").strip().lstrip("\n")
    wickets = []
    for entry in re.finditer(r'(\d+)-(\d+)\s+\(([^,]+),\s*([\d.]+)\s+ov\)', text):
        wickets.append({
            "record_type":    "fall_of_wicket",
            "match_url":       match_url,
            "team":            team,
            "wicket_number":   int(entry.group(1)),
            "score_at_fall":   int(entry.group(2)),
            "player_name":     entry.group(3).strip(),
            "over_at_fall":    float(entry.group(4)),
        })
    return wickets


def classify_and_clean(raw: dict) -> list[dict]:
    """Route a raw JSON object to the correct cleaner(s). Returns 0-N records."""
    table_type   = raw.get("table_type", "")
    player_name  = (raw.get("player_name") or "").strip()

    # Fall-of-wickets embedded in batting rows
    if player_name.startswith("FALL OF WICKETS"):
        return parse_fall_of_wickets(player_name, raw["match_url"], raw.get("team", ""))

    if table_type == "batting":
        rec = clean_batting_row(raw)
        return [rec] if rec else []

    if table_type == "bowling":
        rec = clean_bowling_row(raw)
        return [rec] if rec else []

    # Unknown table type — preserve raw with a label so we can inspect later
    return [{
        "record_type": "unknown",
        "raw":          raw,
    }]


# ─────────────────────────────────────────────
# STEP 3 — READ & CLEAN FILE
# ─────────────────────────────────────────────

def load_and_clean(input_path: str) -> list[dict]:
    cleaned = []
    with open(input_path, "r", encoding="utf-8") as fh:
        for lineno, line in enumerate(fh, 1):
            line = line.strip()
            if not line or line.startswith("//"):   # skip blank lines & JS comments
                continue
            try:
                raw = json.loads(line)
            except json.JSONDecodeError as e:
                print(f"  [WARN] line {lineno}: JSON parse error — {e}")
                continue
            cleaned.extend(classify_and_clean(raw))
    return cleaned


# ─────────────────────────────────────────────
# STEP 4 — DATABASE HELPERS
# ─────────────────────────────────────────────

def get_or_create_match(cursor, url: str, team1: str, team2: str, match_order: str) -> int:
    """
    Query matches table by team1 and team2 names.
    If found: update match_order (if NULL) and return match_id.
    If not found by teams: fallback to URL lookup.
    If still not found: insert new row with all extracted data.
    
    Returns: match_id
    """
    # Step 1: Try to find match by team1 and team2 (regardless of order)
    cursor.execute(
        """
        SELECT match_id, match_order FROM matches 
        WHERE (team1 = %s AND team2 = %s) OR (team1 = %s AND team2 = %s)
        LIMIT 1
        """,
        (team1, team2, team2, team1),
    )
    row = cursor.fetchone()
    if row:
        match_id, existing_match_order = row
        # Update match_order if it's NULL in DB and we have extracted one
        if existing_match_order is None and match_order:
            cursor.execute(
                "UPDATE matches SET match_order = %s WHERE match_id = %s",
                (match_order, match_id),
            )
        return match_id

    # Step 2: Fallback - check by URL
    cursor.execute(
        "SELECT match_id, match_order FROM matches WHERE url = %s",
        (url,),
    )
    row = cursor.fetchone()
    if row:
        match_id, existing_match_order = row
        # Update match_order if it's NULL in DB and we have extracted one
        if existing_match_order is None and match_order:
            cursor.execute(
                "UPDATE matches SET match_order = %s WHERE match_id = %s",
                (match_order, match_id),
            )
        return match_id

    # Step 3: Not found - insert new row with all extracted data
    cursor.execute(
        """
        INSERT INTO matches (team1, team2, winner, ground, match_date, match_order, url)
        VALUES (%s, %s, NULL, 'TBD', '1900-01-01', %s, %s)
        """,
        (team1 or "Unknown", team2 or "Unknown", match_order, url),
    )
    return cursor.lastrowid


def get_or_create_player(cursor, player_name: str, player_link: str | None) -> int:
    """Return player id, inserting a skeleton profile row if not present yet."""
    # prefer lookup by link (stable), fall back to name
    if player_link:
        cursor.execute("SELECT id FROM player_profile WHERE link = %s", (player_link,))
        row = cursor.fetchone()
        if row:
            return row[0]

    cursor.execute("SELECT id FROM player_profile WHERE full_name = %s", (player_name,))
    row = cursor.fetchone()
    if row:
        return row[0]

    cursor.execute(
        "INSERT INTO player_profile (full_name, link) VALUES (%s, %s)",
        (player_name, player_link),
    )
    return cursor.lastrowid


# ─────────────────────────────────────────────
# STEP 5 — INSERT RECORDS
# ─────────────────────────────────────────────

def insert_batting(cursor, rec: dict, match_id: int, player_id: int):
    cursor.execute(
        """
        INSERT INTO batting_stats
            (match_id, team, player_id,
             runs_scored, balls_faced, minutes_played,
             fours, sixes, strike_rate, dismissal_info,
             wicket_number, score_at_fall, over_at_fall)
        VALUES (%s,%s,%s, %s,%s,%s, %s,%s,%s,%s, %s,%s,%s)
        """,
        (
            match_id, rec["team"], player_id,
            rec["runs_scored"], rec["balls_faced"], rec["minutes_played"],
            rec["fours"], rec["sixes"], rec["strike_rate"], rec["dismissal_info"],
            rec.get("wicket_number"), rec.get("score_at_fall"), rec.get("over_at_fall"),
        ),
    )


def insert_bowling(cursor, rec: dict, match_id: int, player_id: int):
    cursor.execute(
        """
        INSERT INTO bowling_stats
            (match_id, team, player_id,
             overs_bowled, maidens, runs_conceded,
             wickets_taken, economy_rate, dot_balls, wides, no_balls)
        VALUES (%s,%s,%s, %s,%s,%s, %s,%s,%s,%s,%s)
        """,
        (
            match_id, rec["team"], player_id,
            rec["overs_bowled"], rec["maidens"], rec["runs_conceded"],
            rec["wickets_taken"], rec["economy_rate"],
            rec["dot_balls"], rec["wides"], rec["no_balls"],
        ),
    )


def merge_fow_with_batting(batting_records: list, fow_records: list) -> list:
    """
    Merge fall-of-wicket data into batting records based on:
    - match_url, team, player_name must match
    Fall-of-wicket records are not inserted separately; data goes into batting table.
    """
    # Create a lookup map for fall-of-wickets: (match_url, team) -> {player_name -> fow_data}
    fow_map = {}
    for fow in fow_records:
        key = (fow["match_url"], fow["team"])
        if key not in fow_map:
            fow_map[key] = {}
        fow_map[key][fow["player_name"]] = fow

    # Enrich batting records with fall-of-wicket info
    enriched = []
    for bat in batting_records:
        key = (bat["match_url"], bat["team"])
        if key in fow_map and bat["player_name"] in fow_map[key]:
            fow_data = fow_map[key][bat["player_name"]]
            bat["wicket_number"]  = fow_data.get("wicket_number")
            bat["score_at_fall"]  = fow_data.get("score_at_fall")
            bat["over_at_fall"]   = fow_data.get("over_at_fall")
        enriched.append(bat)

    return enriched


# ─────────────────────────────────────────────
# MAIN
# ─────────────────────────────────────────────

def main():
    # ── 1. Clean raw file ──────────────────────────────────────────────
    print(f"Reading  : {INPUT_FILE}")
    cleaned_records = load_and_clean(INPUT_FILE)

    batting_records = [r for r in cleaned_records if r["record_type"] == "batting"]
    bowling_records = [r for r in cleaned_records if r["record_type"] == "bowling"]
    fow_records     = [r for r in cleaned_records if r["record_type"] == "fall_of_wicket"]
    unknown_records = [r for r in cleaned_records if r["record_type"] == "unknown"]

    print(f"  batting        : {len(batting_records)}")
    print(f"  bowling        : {len(bowling_records)}")
    print(f"  fall_of_wicket : {len(fow_records)}")
    print(f"  unknown        : {len(unknown_records)}")

    # ── 1.5 Merge fall-of-wicket data into batting records ──────────────
    batting_records = merge_fow_with_batting(batting_records, fow_records)

    # ── 2. Write cleaned JSON ──────────────────────────────────────────
    output = {
        "batting":        batting_records,
        "bowling":        bowling_records,
        "fall_of_wicket": fow_records,
        "unknown":        unknown_records,
    }
    with open(OUTPUT_FILE, "w", encoding="utf-8") as fh:
        json.dump(output, fh, indent=2, ensure_ascii=False)
    print(f"\nCleaned data written to: {OUTPUT_FILE}")

    # ── 3. DB insertion ────────────────────────────────────────────────
    print("\nConnecting to MySQL …")
    try:
        conn = mysql.connector.connect(**DB_CONFIG)
    except mysql.connector.Error as err:
        print(f"  [ERROR] Cannot connect to DB: {err}")
        sys.exit(1)

    cursor = conn.cursor()

    inserted_batting = 0
    inserted_bowling = 0
    errors           = 0

    # DB insertion code (commented out)
    all_stats = [(r, "batting") for r in batting_records] + \
                [(r, "bowling") for r in bowling_records]

    for rec, rtype in all_stats:
        try:
            info = parse_match_url(rec["match_url"])
            match_id  = get_or_create_match(cursor, rec["match_url"], 
                                            info["team1"], info["team2"], info["match_order"])
            player_id = get_or_create_player(cursor, rec["player_name"], rec.get("player_link"))
            
            if rtype == "batting":
                insert_batting(cursor, rec, match_id, player_id)
                inserted_batting += 1
            else:
                insert_bowling(cursor, rec, match_id, player_id)
                inserted_bowling += 1
        except Exception as e:
            errors += 1
            print(f"  [ERROR] {rtype} | {rec.get('player_name')} | {e}")
            conn.rollback()
            continue

    conn.commit()
    cursor.close() 
    conn.close()

    print(f"\n✓ Inserted batting rows : {inserted_batting}")
    print(f"✓ Inserted bowling rows : {inserted_bowling}")
    if errors:
        print(f"✗ Errors               : {errors}")
    else:
        print("  No errors.")

        conn.commit()



if __name__ == "__main__":
    main()
