import time
import json
import pandas as pd
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.firefox.service import Service
from webdriver_manager.firefox import GeckoDriverManager

# -------------------------------
# Load player links
# -------------------------------
df = pd.read_csv("D:\\crIcket_analysisproject\\player_links.csv")   # column: link
links = df['player_link'].dropna().tolist()

# -------------------------------
# Setup browser
# -------------------------------
driver = webdriver.Firefox(service=Service(GeckoDriverManager().install()))
driver.maximize_window()

# -------------------------------
# Helper function
# -------------------------------
def extract_section(selector):
    try:
        element = driver.find_element(By.CSS_SELECTOR, selector)
        return element.text.strip()
    except:
        return None

# -------------------------------
# Store all players
# -------------------------------
all_players = []

for url in links:
    driver.get(url)
    time.sleep(3)

    player = {"url": url}

    # -------------------------------
    # Extract sections
    # -------------------------------
    player["basic_info"] = extract_section(
        "#main-container > div.ds-relative > div > div.ds-flex.ds-space-x-5 > div.ds-grow > div:nth-child(2) > div > div > div.ds-grid.lg\\:ds-grid-cols-3.ds-grid-cols-2.ds-gap-4.ds-mb-8"
    )

    player["career_stats"] = extract_section(
        "#main-container > div.ds-relative > div > div.ds-flex.ds-space-x-5 > div.ds-grow > div:nth-child(3)"
    )

    player["batting_stats"] = extract_section(
        "#main-container > div.ds-relative > div > div.ds-flex.ds-space-x-5 > div.ds-grow > div:nth-child(4)"
    )

    player["bowling_stats"] = extract_section(
        "#main-container > div.ds-relative > div > div.ds-flex.ds-space-x-5 > div.ds-grow > div:nth-child(7)"
    )

    player["recent_matches"] = extract_section(
        "#main-container > div.ds-relative > div > div.ds-flex.ds-space-x-5 > div.ds-grow > div:nth-child(9)"
    )

    # -------------------------------
    # Remove empty fields
    # -------------------------------
    player = {k: v for k, v in player.items() if v}

    all_players.append(player)

# -------------------------------
# Save JSON
# -------------------------------
with open("players_data.json", "w", encoding="utf-8") as f:
    json.dump(all_players, f, indent=4, ensure_ascii=False)

print("JSON saved successfully!")
driver.quit()