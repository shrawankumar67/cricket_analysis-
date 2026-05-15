import pandas as pd
import mysql.connector
import re

# =========================
# MYSQL CONNECTION
# =========================
conn = mysql.connector.connect(
    host="localhost",
    user="root",
    password="sql@12345",
    database="cricket_analysis"
)

cursor = conn.cursor()

# =========================
# LOAD CSV
# =========================
df = pd.read_csv("player_profile.csv")

# =========================
# CLEAN COLUMN NAMES
# =========================
df.columns = [col.strip().lower().replace(" ", "_") for col in df.columns]

# =========================
# FUNCTION TO EXTRACT AGE
# Example: "37y 201d" -> 37
# =========================
def extract_age(age_text):
    if pd.isna(age_text):
        return None

    match = re.search(r"(\d+)", str(age_text))
    return int(match.group(1)) if match else None


# =========================
# TRACK PLAYERS NOT FOUND
# =========================
not_found_players = []

# =========================
# UPDATE PLAYER DATA
# =========================
for _, row in df.iterrows():

    full_name = str(row["full_name"]).strip().lower()

    born = row.get("born")
    age = extract_age(row.get("age"))
    batting_style = row.get("batting_style")
    bowling_style = row.get("bowling_style")
    playing_role = row.get("playing_role")
    link = row.get("link")

    # CHECK PLAYER EXISTS
    cursor.execute("""
        SELECT id
        FROM player_profile
        WHERE LOWER(full_name) = %s
    """, (full_name,))

    result = cursor.fetchone()

    if result:

        # UPDATE EXISTING PLAYER
        cursor.execute("""
            UPDATE player_profile
            SET
                born = %s,
                age = %s,
                batting_style = %s,
                bowling_style = %s,
                playing_role = %s,
                link = %s
            WHERE LOWER(full_name) = %s
        """, (
            born,
            age,
            batting_style,
            bowling_style,
            playing_role,
            link,
            full_name
        ))

    else:
        not_found_players.append(full_name)

# =========================
# COMMIT CHANGES
# =========================
conn.commit()

# =========================
# PRINT PLAYERS NOT FOUND
# =========================
print("\nPlayers Not Found In Database:")
print("=" * 40)

for player in not_found_players:
    print(player)

print(f"\nTotal Not Found: {len(not_found_players)}")

# =========================
# CLOSE CONNECTION
# =========================
cursor.close()
conn.close()

print("\nPlayer profile update completed.")