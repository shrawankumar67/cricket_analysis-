import csv
import time
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.firefox.service import Service
from webdriver_manager.firefox import GeckoDriverManager

# ---- LOAD PLAYER LINKS FROM CSV ----
player_links = []

with open("player_links.csv", "r", encoding="utf-8") as f:
    reader = csv.DictReader(f)
    for row in reader:
        player_links.append(row["player_link"])

# ---- SETUP DRIVER ----
driver = webdriver.Firefox(service=Service(GeckoDriverManager().install()))

# ---- SAFE FUNCTION ----
def get_text(selector):
    try:
        return driver.find_element(By.CSS_SELECTOR, selector).text
    except:
        return ""

# ---- OUTPUT CSV ----
with open("final_players_data.csv", "w", newline="", encoding="utf-8") as f:
    writer = csv.writer(f)

    writer.writerow([
        "player_url",
        "basic_info",
        "section_2",
        "section_3",
        "section_4",
        "section_5",
        "section_6"
    ])

    # ---- LOOP ----
    for url in player_links:
        print(f"Scraping: {url}")
        driver.get(url)
        time.sleep(3)

        # ✅ MAIN IMPORTANT SELECTOR (your #1)
        basic_info = get_text(
            "div.ds-grid.lg\\:ds-grid-cols-3.ds-grid-cols-2.ds-gap-4.ds-mb-8"
        )

        # ✅ GET ALL SECTIONS (better than nth-child)
        sections = driver.find_elements(By.CSS_SELECTOR, "div.ds-grow > div")

        def get_section(index):
            try:
                return sections[index].text
            except:
                return ""

        section_2 = get_section(1)
        section_3 = get_section(2)
        section_4 = get_section(3)
        section_5 = get_section(4)
        section_6 = get_section(5)

        # ---- SAVE ----
        writer.writerow([
            url,
            basic_info,
            section_2,
            section_3,
            section_4,
            section_5,
            section_6
        ])

driver.quit()

print("✅ All player data saved in final_players_data.csv")