"""Players Not Found:
========================================
mark watt
alzarri joseph
lockie ferguson
dasun shanaka
mitchell starc
mitchell santner
roelof van der merwe
ish sodhi
gerhard erasmus
jason holder
kasun rajitha
bhuvneshwar kumar
sam curran
axar patel
fareed ahmad
logan van beek

Total Not Found: 16
"""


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
# FULL NAME -> SHORT NAME MAPPING
# =========================
name_mapping = {
    "adil usman rashid": "adil rashid",
    "afif hossain dhrubo": "afif hossain",
    "aiden kyle markram": "aiden markram",
    "akeal jerome hosein": "akeal hosein",
    "alzarri shaheim joseph": "alzarri joseph",
    "anrich arno nortje": "anrich nortje",
    "ashton charles agar": "ashton agar",
    "axar rajeshbhai patel": "axar patel",
    "barry john mccarthy": "barry mccarthy",
    "benjamin andrew stokes": "ben stokes",
    "bernard martinus scholtz": "bernard scholtz",
    "bhuvneshwar kumar singh": "bhuvneshwar kumar",
    "bradley thomas james wheal": "brad wheal",
    "brandon dale glover": "brandon glover",
    "calum scott macleod": "calum macleod",
    "cameron donald green": "cameron green",
    "kariyawasam indipalage charith asalanka": "charith asalanka",
    "christopher nicholas greaves": "chris greaves",
    "christopher james jordan": "chris jordan",
    "christopher roger woakes": "chris woakes",
    "colin niel ackermann": "colin ackermann",
    "madagamagamage dasun shanaka": "dasun shanaka",
    "dhananjaya maduranga de silva": "dhananjaya de silva",
    "pathira vasan dushmantha chameera": "dushmantha chameera",
    "ebadot hossain chowdhury": "ebadot hossain",
    "fareed ahmad malik": "fareed ahmad",
    "fionn philip hand": "fionn hand",
    "frederick jack klaassen": "fred klaassen",
    "gareth james delany": "gareth delany",
    "george henry dockrell": "george dockrell",
    "merwe gerhard erasmus": "gerhard erasmus",
    "glenn james maxwell": "glenn maxwell",
    "hardik himanshu pandya": "hardik pandya",
    "inderbir singh sodhi": "ish sodhi",
    "johannes jonathan smit": "jj smit",
    "jan nicolaas frylinck": "jan frylinck",
    "jason omar holder": "jason holder",
    "joshua henry davey": "josh davey",
    "josh reginald hazlewood": "josh hazlewood",
    "joshua brian little": "josh little",
    "muhammad junaid siddique": "junaid siddique",
    "kane william richardson": "kane richardson",
    "karthik palaniapan meiyappan": "karthik meiyappan",
    "chandrasekara arachchilage kasun rajitha": "kasun rajitha",
    "keshav athmanand maharaj": "keshav maharaj",
    "kyle rico mayers": "kyle mayers",
    "chandradasa brahammana ralalage lahiru sudesh kumara": "lahiru kumara",
    "liam stephen livingstone": "liam livingstone",
    "lachlan hammond ferguson": "lockie ferguson",
    "logan verjus van beek": "logan van beek",
    "luke mafuwa jongwe": "luke jongwe",
    "lungisani true-man ngidi": "lungi ngidi",
    "morawakage maheesh theekshana": "maheesh theekshana",
    "marcus peter stoinis": "marcus stoinis",
    "mark richard adair": "mark adair",
    "mark robert james watt": "mark watt",
    "mark andrew wood": "mark wood",
    "michael alexander leask": "michael leask",
    "mitchell ross marsh": "mitchell marsh",
    "mitchell josef santner": "mitchell santner",
    "mitchell aaron starc": "mitchell starc",
    "moeen munir ali": "moeen ali",
    "mohammed shami ahmed": "mohammed shami",
    "mosaddek hossain saikat": "mosaddek hossain",
    "naveen-ul-haq murid": "naveen-ul-haq",
    "obed christopher mccoy": "obed mccoy",
    "odean fabian smith": "odean smith",
    "patrick james cummins": "pat cummins",
    "paul adriaan van meekeren": "paul van meekeren",
    "pramod madushan liyanagamage": "pramod madushan",
    "rashid khan arman": "rashid khan",
    "roelof erasmus van der merwe": "roelof van der merwe",
    "ryan ponsonby burl": "ryan burl",
    "safyaan mohammed sharif": "safyaan sharif",
    "samuel matthew curran": "sam curran",
    "sean colin williams": "sean williams",
    "mohammad shoriful islam": "shoriful islam",
    "sikandar raza butt": "sikandar raza",
    "tendai larry chatara": "tendai chatara",
    "timothy james gerard pringle": "tim pringle",
    "timothy grant southee": "tim southee",
    "trent alexander boult": "trent boult",
    "pinnaduwage wanindu hasaranga de silva": "wanindu hasaranga",
    "wayne dillon parnell": "wayne parnell",
    "wellington pedzisai masakadza": "wellington masakadza",
    "wessly nyasha madhevere": "wessly madhevere"
}

# =========================
# FUNCTION TO EXTRACT AGE
# =========================
def extract_age(age_text):
    if pd.isna(age_text):
        return None

    match = re.search(r"(\d+)", str(age_text))
    return int(match.group(1)) if match else None


# =========================
# TRACK PLAYERS
# =========================
updated_players = []
not_found_players = []

# =========================
# PROCESS ONLY MAPPED PLAYERS
# =========================
for _, row in df.iterrows():

    csv_full_name = str(row["full_name"]).strip().lower()

    # ONLY PROCESS PLAYERS IN MAPPING
    if csv_full_name not in name_mapping:
        continue

    short_name = name_mapping[csv_full_name]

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
    """, (short_name,))

    result = cursor.fetchone()

    if result:

        # UPDATE PLAYER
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
            short_name
        ))

        updated_players.append(short_name)

    else:
        not_found_players.append(short_name)

# =========================
# SAVE CHANGES
# =========================
conn.commit()

# =========================
# OUTPUT
# =========================
print("\nUpdated Players:")
print("=" * 40)

for player in updated_players:
    print(player)

print(f"\nTotal Updated: {len(updated_players)}")

print("\nPlayers Not Found:")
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