from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.firefox.service import Service
from webdriver_manager.firefox import GeckoDriverManager
import time
import csv
import json

file_path = "bowling.json"

player_links = set()  # use set to avoid duplicates

with open(file_path, "r") as f:
    for line in f:
        data = json.loads(line)
        
        link = data.get("player_link")
        name = data.get("player_name")
        
        # filter conditions
        if link and name and "match-photo" not in link:
            player_links.add(link)

# convert to list
player_links = list(player_links)

print(player_links)
print("Total unique players:", len(player_links))


# ---- setup driver ----
driver = webdriver.Firefox(service=Service(GeckoDriverManager().install()))

# ---- output file ----
with open("players_data.csv", "w", newline="", encoding="utf-8") as f:
    writer = csv.writer(f)
    writer.writerow([
        "player_url", "section1", "section2", "section3",
        "section4", "section5", "section6"
    ])

    for url in player_links:
        print(f"Scraping: {url}")
        driver.get(url)
        time.sleep(3)

        def get_text(selector):
            try:
                return driver.find_element(By.CSS_SELECTOR, selector).text
            except:
                return ""

        # ---- your selectors ----
        section1 = get_text("#main-container > div.ds-relative > div > div.ds-flex.ds-space-x-5 > div.ds-grow > div:nth-child(2) > div > div > div.ds-grid.lg\\:ds-grid-cols-3.ds-grid-cols-2.ds-gap-4.ds-mb-8")
        
        section2 = get_text("#main-container > div.ds-relative > div > div.ds-flex.ds-space-x-5 > div.ds-grow > div:nth-child(3)")
        
        section3 = get_text("#main-container > div.ds-relative > div > div.ds-flex.ds-space-x-5 > div.ds-grow > div:nth-child(4)")
        
        section4 = get_text("#main-container > div.ds-relative > div > div.ds-flex.ds-space-x-5 > div.ds-grow > div:nth-child(7)")
        
        section5 = get_text("#main-container > div.ds-relative > div > div.ds-flex.ds-space-x-5 > div.ds-grow > div:nth-child(9)")
        
        section6 = get_text("#main-container > div.ds-relative > div > div.ds-flex.ds-space-x-5 > div.ds-grow > div:nth-child(6) > div.ds-p-0")

        writer.writerow([
            url, section1, section2, section3,
            section4, section5, section6
        ])

driver.quit()

print("✅ Data saved to players_data.csv")