from selenium import webdriver
from selenium.webdriver.common.by import By
from webdriver_manager.chrome import ChromeDriverManager
from selenium.webdriver.chrome.service import Service
import pandas as pd
import time
import json

url = "https://www.espncricinfo.com/records/tournament/team-match-results/icc-men-s-t20-world-cup-2022-23-14450"

service = Service(ChromeDriverManager().install())
driver = webdriver.Chrome(service=service)

driver.get(url)

time.sleep(8)

headers = driver.find_elements(By.CSS_SELECTOR, "table thead th")
columns = [h.text for h in headers]

rows = driver.find_elements(By.CSS_SELECTOR, "table tbody tr")

data = []
scorecard_links = []

for row in rows: 
    cols = row.find_elements(By.TAG_NAME, "td")
    cols_text = [col.text for col in cols]

    # Extract scorecard link from last column
    link = cols[-1].find_element(By.TAG_NAME, "a").get_attribute("href")
    
    scorecard_links.append(link)
    data.append(cols_text)

df = pd.DataFrame(data, columns=columns)

# Save CSV
df.to_csv("t20_worldcup_matches.csv", index=False)

# Save JSON (only scorecard links)
with open("scorecard_data.json", "w") as f:
    json.dump(scorecard_links, f, indent=4)

print(df.head())

driver.quit()