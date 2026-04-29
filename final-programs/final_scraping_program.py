from selenium import webdriver
from selenium.webdriver.common.by import By
from webdriver_manager.microsoft import EdgeChromiumDriverManager
from selenium.webdriver.edge.service import Service
from selenium.webdriver.edge.options import Options
import time
import json
import random

# -------- Random User Agents (Edge-based) --------
user_agents = [
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36 Edg/120.0.0.0",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/119.0.0.0 Safari/537.36 Edg/119.0.0.0",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/118.0.0.0 Safari/537.36 Edg/118.0.0.0",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/121.0.0.0 Safari/537.36 Edg/121.0.0.0"
]

# -------- Edge Options --------
options = Options()

# Set random user agent
options.add_argument(f"user-agent={random.choice(user_agents)}")

# -------- Disable WebDriver detection flags --------
options.add_argument("--disable-blink-features=AutomationControlled")
options.add_experimental_option("excludeSwitches", ["enable-automation"])
options.add_experimental_option("useAutomationExtension", False)

# -------- Mimic real browser behavior --------
options.add_argument("--disable-infobars")
options.add_argument("--no-sandbox")
options.add_argument("--disable-dev-shm-usage")
options.add_argument("--disable-gpu")

service = Service(EdgeChromiumDriverManager().install())
driver = webdriver.Edge(service=service, options=options)

# -------- Remove WebDriver property via JS --------
driver.execute_cdp_cmd("Page.addScriptToEvaluateOnNewDocument", {
    "source": "Object.defineProperty(navigator, 'webdriver', {get: () => undefined})"
})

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
    driver.execute_cdp_cmd("Page.addScriptToEvaluateOnNewDocument", {
        "source": "Object.defineProperty(navigator, 'webdriver', {get: () => undefined})"
    })

    blocks = driver.find_elements(By.CSS_SELECTOR, "div.ds-mb-2")

    for block in blocks:
        try:

            if(--){

            }
                
            if(--){
                div-p --> key
                div.div --> 
            }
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