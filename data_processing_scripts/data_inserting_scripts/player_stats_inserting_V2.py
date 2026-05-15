"""
insert_player_data.py
---------------------
Reads a player JSON file (e.g. mitchell-santner-502714.json) and inserts /
updates data across four MySQL tables:

    player_profile       – personal bio
    player_stats         – batting + bowling career stats (format & tournament)
    player_records       – notable records
    player_recent_matches – recent match appearances

Usage:
    python insert_player_data.py --file mitchell-santner-502714.json \
        --host localhost --port 3306 \
        --user root --password secret --database cricket_db

All credentials can also be set via environment variables:
    DB_HOST, DB_PORT, DB_USER, DB_PASSWORD, DB_NAME
"""

import json
import os
import re
import sys
from datetime import datetime

import mysql.connector
from mysql.connector import Error


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def parse_int(val):
    """Return int or None."""
    try:
        return int(val)
    except (TypeError, ValueError):
        return None


def parse_decimal(val):
    """Return float or None."""
    try:
        return float(val)
    except (TypeError, ValueError):
        return None


def parse_age(age_str):
    """Extract numeric age from strings like '34y 95d'."""
    if not age_str:
        return None
    match = re.match(r"(\d+)y", str(age_str))
    return int(match.group(1)) if match else None


def parse_date(date_str):
    """Parse dates like '23-Apr-2026' → datetime.date or None."""
    if not date_str or date_str.strip() == "--":
        return None
    for fmt in ("%d-%b-%Y", "%Y-%m-%d"):
        try:
            return datetime.strptime(date_str.strip(), fmt).date()
        except ValueError:
            continue
    return None


def safe_str(val, max_len=None):
    """Return stripped string or None; optionally truncate."""
    if val is None:
        return None
    s = str(val).strip()
    if not s or s == "--":
        return None
    if max_len:
        s = s[:max_len]
    return s


# ---------------------------------------------------------------------------
# DB layer
# ---------------------------------------------------------------------------

def get_connection(args):
    return mysql.connector.connect(
        host=args.host,
        port=args.port,
        user=args.user,
        password=args.password,
        database=args.database,
        autocommit=False,
    )


# ---------------------------------------------------------------------------
# player_profile
# ---------------------------------------------------------------------------

def upsert_player_profile(cursor, player_info):
    """
    Step 1 - Search by short `name` field.
             If found: fill NULL bio columns, capture player_id.
    Step 2 - Search by `full_name` field (regardless of step 1 result).
             If found: replace stored full_name with short name (when available).
             If step 1 found nothing: also fill NULL bio columns from this row.
    Insert - If neither search found a row, insert a new record.
             When `name` is absent from JSON, full_name is stored as-is.
    """
    name      = safe_str(player_info.get("name"))
    full_name = safe_str(player_info.get("full_name"))

    # Value stored in the full_name column: prefer short name, fall back to full_name
    display_name = name or full_name
    if not display_name:
        raise ValueError("Player has neither 'name' nor 'full_name' in JSON.")

    born          = safe_str(player_info.get("born"))
    age           = parse_age(player_info.get("age"))
    batting_style = safe_str(player_info.get("batting_style"))
    bowling_style = safe_str(player_info.get("bowling_style"))
    playing_role  = safe_str(player_info.get("playing_role"))

    def fill_null_bio(row, player_id):
        """Update only NULL bio columns for an existing row."""
        updates = {}
        if row[1] is None and born:
            updates["born"] = born
        if row[2] is None and age is not None:
            updates["age"] = age
        if row[3] is None and batting_style:
            updates["batting_style"] = batting_style
        if row[4] is None and bowling_style:
            updates["bowling_style"] = bowling_style
        if row[5] is None and playing_role:
            updates["playing_role"] = playing_role
        if updates:
            set_clause = ", ".join(f"{col} = %s" for col in updates)
            cursor.execute(
                f"UPDATE player_profile SET {set_clause} WHERE id = %s",
                (*updates.values(), player_id),
            )
            print(f"[profile] Updated NULL columns: {list(updates.keys())}")
        else:
            print("[profile] No NULL bio columns to update.")

    player_id = None

    # ------------------------------------------------------------------
    # Step 1: search by short name
    # ------------------------------------------------------------------
    if name:
        cursor.execute(
            "SELECT id, born, age, batting_style, bowling_style, playing_role "
            "FROM player_profile WHERE full_name = %s LIMIT 1",
            (name,),
        )
        row = cursor.fetchone()
        if row:
            player_id = row[0]
            print(f"[profile] Found player by name '{name}' (id={player_id}).")
            fill_null_bio(row, player_id)
            print(f"player data inserted with 'name' ==> {name}")

            # Also delete any duplicate row stored under full_name
            if full_name and full_name != name:
                cursor.execute(
                    "SELECT id FROM player_profile WHERE full_name = %s LIMIT 1",
                    (full_name,),
                )
                dup = cursor.fetchone()
                if dup:
                    cursor.execute(
                        "DELETE FROM player_profile WHERE id = %s",
                        (dup[0],),
                    )
                    print(f"[profile] Deleted duplicate full_name record '{full_name}' (id={dup[0]}).")

    # ------------------------------------------------------------------
    # Step 2: search by full_name and replace with short name if found
    # ------------------------------------------------------------------
    if full_name:
        cursor.execute(
            "SELECT id, born, age, batting_style, bowling_style, playing_role "
            "FROM player_profile WHERE full_name = %s LIMIT 1",
            (full_name,),
        )
        row = cursor.fetchone()
        if row:
            fn_player_id = row[0]
            print(f"[profile] Found player by full_name '{full_name}' (id={fn_player_id}).")
            if name:
                # Replace stored full_name with the short name
                cursor.execute(
                    "UPDATE player_profile SET full_name = %s WHERE id = %s",
                    (name, fn_player_id),
                )
                print(f"[profile] Replaced full_name '{full_name}' -> '{name}'.")
            if player_id is None:
                # Not found in step 1, so adopt this row and fill NULLs
                player_id = fn_player_id
                fill_null_bio(row, player_id)

    # ------------------------------------------------------------------
    # Insert: no matching row found in either step
    # ------------------------------------------------------------------
    if player_id is None:
        cursor.execute(
            """
            INSERT INTO player_profile (full_name, born, age, batting_style,
                                        bowling_style, playing_role)
            VALUES (%s, %s, %s, %s, %s, %s)
            """,
            (display_name, born, age, batting_style, bowling_style, playing_role),
        )
        player_id = cursor.lastrowid
        print(f"[profile] Inserted new player '{display_name}' (id={player_id}).")

    return player_id


# ---------------------------------------------------------------------------
# player_stats  (batting section + bowling section combined per format)
# ---------------------------------------------------------------------------

def insert_player_stats(cursor, player_id, career_stats, t20_stats):
    """
    career_stats has section_1 (bowling) and section_2 (batting).
    t20_stats   has section_1 (bowling) and section_2 (batting).

    The 'format' column comes from:
      - career_stats rows  → row["Format"]
      - t20_stats rows     → row["Tournament"]

    We merge bowling + batting rows by format key, then insert one row
    per format into player_stats.
    """

    def bowling_map(rows, key_field):
        """Return {format_key: row_dict} for bowling data."""
        return {r[key_field]: r for r in rows}

    def batting_map(rows, key_field):
        """Return {format_key: row_dict} for batting data."""
        return {r[key_field]: r for r in rows}

    sources = [
        # (bowling_section, batting_section, key_field)
        (career_stats.get("section_1", []), career_stats.get("section_2", []), "Format"),
        (t20_stats.get("section_1", []),    t20_stats.get("section_2", []),    "Tournament"),
    ]

    rows_inserted = 0

    for bowl_rows, bat_rows, key_field in sources:
        bowl_by_fmt = bowling_map(bowl_rows, key_field)
        bat_by_fmt  = batting_map(bat_rows,  key_field)

        all_formats = set(bowl_by_fmt) | set(bat_by_fmt)

        for fmt in all_formats:
            b  = bowl_by_fmt.get(fmt, {})
            bt = bat_by_fmt.get(fmt, {})

            cursor.execute(
                """
                INSERT INTO player_stats (
                    player_id, format,
                    -- batting
                    matches, innings, not_outs, runs, highest_score,
                    average, balls_faced, strike_rate,
                    hundreds, fifties, fours, sixes, catches, stumpings
                ) VALUES (
                    %s, %s,
                    %s, %s, %s, %s, %s,
                    %s, %s, %s,
                    %s, %s, %s, %s, %s, %s
                )
                """,
                (
                    player_id,
                    safe_str(fmt, 50),
                    # batting fields (from batting section; fall back to bowling Mat/Inns)
                    parse_int(bt.get("Mat") or b.get("Mat")),
                    parse_int(bt.get("Inns")),
                    parse_int(bt.get("NO")),
                    parse_int(bt.get("Runs")),
                    safe_str(bt.get("HS"), 10),
                    parse_decimal(bt.get("Ave")),
                    parse_int(bt.get("BF")),
                    parse_decimal(bt.get("SR")),
                    parse_int(bt.get("100s")),
                    parse_int(bt.get("50s")),
                    parse_int(bt.get("4s")),
                    parse_int(bt.get("6s")),
                    parse_int(bt.get("Ct")),
                    parse_int(bt.get("St")),
                ),
            )
            rows_inserted += 1

    print(f"[stats] Inserted {rows_inserted} rows into player_stats.")


# ---------------------------------------------------------------------------
# player_records
# ---------------------------------------------------------------------------

def insert_player_records(cursor, player_id, records_section):
    records = records_section.get("records", [])
    for rec in records:
        cursor.execute(
            """
            INSERT INTO player_records (player_id, record_title, competition, record_url)
            VALUES (%s, %s, %s, %s)
            """,
            (
                player_id,
                safe_str(rec.get("record"), 255),
                safe_str(rec.get("competition"), 100),
                safe_str(rec.get("url"), 300),
            ),
        )
    print(f"[records] Inserted {len(records)} rows into player_records.")


# ---------------------------------------------------------------------------
# player_recent_matches
# ---------------------------------------------------------------------------

def insert_recent_matches(cursor, player_id, recent_matches_section):
    matches = recent_matches_section.get("matches", [])
    for m in matches:
        # Format string may contain extra text like "T20I # 3778" — keep as-is
        cursor.execute(
            """
            INSERT INTO player_recent_matches
                (player_id, match_info, batting_score, bowling_figures,
                 match_date, ground, format, scorecard_url)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
            """,
            (
                player_id,
                safe_str(m.get("Match"), 100),
                safe_str(m.get("Bat"), 20),
                safe_str(m.get("Bowl"), 20),
                parse_date(m.get("Date")),
                safe_str(m.get("Ground"), 100),
                safe_str(m.get("Format"), 50),
                safe_str(m.get("scorecard_url"), 300),
            ),
        )
    print(f"[recent_matches] Inserted {len(matches)} rows into player_recent_matches.")


# ---------------------------------------------------------------------------
# Config  – fill in your values here
# ---------------------------------------------------------------------------

# FOLDER   = "../../scraped_data/players_stats_data"   # path to folder containing player JSON files
# HOST     = "localhost"
# PORT     = 3306
# USER     = "root"
# PASSWORD = "sql@12345"
# DATABASE = "cricket_analysis"


def main():
    class Args:
        host     = HOST
        port     = PORT
        user     = USER
        password = PASSWORD
        database = DATABASE

    args = Args()

    # Collect all JSON files from the folder
    folder = os.path.abspath(FOLDER)
    json_files = [
        os.path.join(folder, f)
        for f in os.listdir(folder)
        if f.endswith(".json")
    ]

    if not json_files:
        print(f"❌ No JSON files found in: {folder}")
        sys.exit(1)

    print(f"Found {len(json_files)} JSON file(s) in '{folder}'.\n")

    try:
        conn   = get_connection(args)
        cursor = conn.cursor()

        for json_file in json_files:
            print(f"── Processing: {os.path.basename(json_file)}")
            with open(json_file, "r", encoding="utf-8") as f:
                data = json.load(f)

            player_info    = data.get("player_info", {})
            career_stats   = data.get("career_stats", {})
            t20_stats      = data.get("t20_stats", {})
            records        = data.get("records", {})
            recent_matches = data.get("recent_matches", {})

            try:
                # 1. Profile
                player_id = upsert_player_profile(cursor, player_info)

                # 2. Stats  (career formats + T20 tournaments → same table)
                insert_player_stats(cursor, player_id, career_stats, t20_stats)

                # 3. Records
                insert_player_records(cursor, player_id, records)

                # 4. Recent matches
                insert_recent_matches(cursor, player_id, recent_matches)

                conn.commit()
                print(f"   ✅ Committed successfully.\n")

            except Error as e:
                print(f"   ❌ MySQL error for {os.path.basename(json_file)}: {e}", file=sys.stderr)
                conn.rollback()

    except Error as e:
        print(f"\n❌ Failed to connect to database: {e}", file=sys.stderr)
        sys.exit(1)
    finally:
        if 'cursor' in locals():
            cursor.close()
        if 'conn' in locals() and conn.is_connected():
            conn.close()


if __name__ == "__main__":
    main()