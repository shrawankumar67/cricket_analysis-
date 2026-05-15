from selenium import webdriver
from selenium.webdriver.common.by import By
from webdriver_manager.chrome import ChromeDriverManager
from selenium.webdriver.chrome.service import Service
import time
import json

url = "https://www.espncricinfo.com/records/tournament/team-match-results/icc-men-s-t20-world-cup-2022-23-14450"
service = Service(ChromeDriverManager().install())
driver = webdriver.Chrome(service=service)

driver.get(url)

time.sleep(8)

rows = driver.find_elements(By.CSS_SELECTOR, "table tbody tr")

data = []

for row in rows:
    cols = row.find_elements(By.TAG_NAME, "td")
    cols_text = [col.text for col in cols]

    # extract scorecard link from last column
    link = cols[-1].find_element(By.TAG_NAME, "a").get_attribute("href")

    # replace last column text with link
    cols_text[-1] = link

    # push entire array into main array
    data.append(cols_text)

# write array to JSON file
with open("matches.json", "w", encoding="utf-8") as f:
    json.dump(data, f, indent=4)

print("Saved", len(data), "rows")

driver.quit()