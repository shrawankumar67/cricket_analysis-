from selenium import webdriver
from selenium.webdriver.common.by import By
from webdriver_manager.firefox import GeckoDriverManager
from selenium.webdriver.firefox.service import Service
from selenium.webdriver.firefox.options import Options
import time
import json
import random

# -------- Random User Agents (Firefox-based) --------
user_agents = [
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:122.0) Gecko/20100101 Firefox/122.0",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10.15; rv:121.0) Gecko/20100101 Firefox/121.0",
    "Mozilla/5.0 (X11; Linux x86_64; rv:120.0) Gecko/20100101 Firefox/120.0",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:119.0) Gecko/20100101 Firefox/119.0"
]

# -------- Firefox Options --------
options = Options()

# Set random user agent
options.set_preference("general.useragent.override", random.choice(user_agents))

# -------- Disable WebDriver detection flags --------
options.set_preference("dom.webdriver.enabled", False)
options.set_preference("useAutomationExtension", False)
options.set_preference("privacy.resistFingerprinting", False)

# -------- Mimic real browser behavior --------
options.set_preference("media.peerconnection.enabled", False)   # Disable WebRTC leak
options.set_preference("network.http.sendRefererHeader", 2)
options.set_preference("javascript.enabled", True)

service = Service(GeckoDriverManager().install())
driver = webdriver.Firefox(service=service, options=options)

# -------- Remove WebDriver property via JS (Firefox CDP equivalent) --------
driver.execute_script("Object.defineProperty(navigator, 'webdriver', {get: () => undefined})")

url = "https://www.espncricinfo.com/records/tournament/team-match-results/icc-men-s-t20-world-cup-2022-23-14450"

driver.get(url)
time.sleep(random.uniform(4, 7))

rows = driver.find_elements(By.CSS_SELECTOR, "table tbody tr")
match_links = []

# -------- Extract match links --------
for row in rows:
    cols = row.find_elements(By.TAG_NAME, "td")
    try:
        link = cols[-1].find_element(By.TAG_NAME, "a").get_attribute("href")
        match_links.append(link)
    except:
        continue  # Skip rows without links

print("Total matches:", len(match_links))


def append_json(file, data):
    with open(file, "a", encoding="utf-8") as f:
        json.dump(data, f)
        f.write("\n")


# -------- Visit each match --------
for match_url in match_links:

    print("Scraping:", match_url)
    delay = random.uniform(3, 6)
    print("Waiting", round(delay, 2), "seconds")
    time.sleep(delay)

    driver.get(match_url)

    # Re-patch webdriver flag on every new page load
    driver.execute_script("Object.defineProperty(navigator, 'webdriver', {get: () => undefined})")

    blocks = driver.find_elements(By.CSS_SELECTOR, "div.ds-mb-2")

    for block in blocks:
        try:
            team_name = block.find_element(By.CSS_SELECTOR, "span.ds-text-title-1").text
            tables = block.find_elements(By.TAG_NAME, "table")

            for table in tables:
                headers = [h.text.strip() for h in table.find_elements(By.TAG_NAME, "th")]

                if not headers:
                    continue

                if "BATTING" in headers[0].upper():
                    file_name = "batting.json"
                    table_type = "batting"
                else:
                    file_name = "bowling.json"
                    table_type = "bowling"

                table_rows = table.find_elements(By.CSS_SELECTOR, "tbody tr")

                for r in table_rows:
                    cols = r.find_elements(By.TAG_NAME, "td")

                    if len(cols) == 0:
                        continue

                    obj = {
                        "match_url": match_url,
                        "team": team_name,
                        "table_type": table_type
                    }

                    # Player name + link
                    try:
                        player_anchor = cols[0].find_element(By.TAG_NAME, "a")
                        obj["player_name"] = player_anchor.text.strip()
                        obj["player_link"] = player_anchor.get_attribute("href")
                    except:
                        obj["player_name"] = cols[0].text.strip()
                        obj["player_link"] = None

                    # Remaining columns
                    for i in range(1, min(len(headers), len(cols))):
                        obj[headers[i]] = cols[i].text.strip()

                    append_json(file_name, obj)

        except:
            continue

driver.quit()
print("Scraping completed")