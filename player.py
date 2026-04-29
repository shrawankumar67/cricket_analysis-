import json
import time
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.service import Service
from webdriver_manager.chrome import ChromeDriverManager

# Setup driver
options = webdriver.ChromeOptions()
options.add_argument("--start-maximized")
options.add_argument("--disable-blink-features=AutomationControlled")

driver = webdriver.Chrome(service=Service(ChromeDriverManager().install()), options=options)

# Load your JSON file
with open("bowling.json", "r", encoding="utf-8") as f:
    players = json.load(f)

all_players = []
seen_links = set()

for player in players:
    name = player.get("name", "").strip()
    link = player.get("player_link", "").strip()

    # Skip empty or duplicate
    if not link or link in seen_links:
        continue

    seen_links.add(link)

    try:
        driver.get(link)
        time.sleep(2)  # wait for page to load

        # Extract data (update XPaths if needed)
        try:
            player_name = driver.find_element(By.TAG_NAME, "h1").text
        except:
            player_name = name

        try:
            role = driver.find_element(By.//*[@id="main-container"]/div[5]/div/div[2]/div[2]/div[2]/div/div/div[1], "//p[contains(text(),'Role')]").text
        except:
            role = "N/A"

        try:
            batting_style = driver.find_element(By.XPATH, "//p[contains(text(),'Batting Style')]").text
        except:
            batting_style = "N/A"

        try:
            bowling_style = driver.find_element(By.XPATH, "//p[contains(text(),'Bowling Style')]").text
        except:
            bowling_style = "N/A"

        player_data = {
            "name": player_name,
            "role": role,
            "batting_style": batting_style,
            "bowling_style": bowling_style,
            "link": link
        }

        print("Scraped:", player_name)
        all_players.append(player_data)

    except Exception as e:
        print("Error:", link, e)

# Close browser
driver.quit()

# Save output
with open("player_details.json", "w", encoding="utf-8") as f:
    json.dump(all_players, f, indent=4)

print("✅ Data saved to player_details.json")