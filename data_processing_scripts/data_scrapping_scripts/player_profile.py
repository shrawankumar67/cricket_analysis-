import pandas as pd
import time
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.firefox.service import Service
from webdriver_manager.firefox import GeckoDriverManager
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC

# Load CSV
df = pd.read_csv("D:\\crIcket_analysisproject\\player_links.csv")

# Clean column names (fix your previous error)
df.columns = df.columns.str.strip().str.lower()

print("Columns:", df.columns)

# Change 'link' if your column name is different
links = df['player_link'].dropna().tolist()

# Setup Firefox
options = webdriver.FirefoxOptions()
options.add_argument("--start-maximized")

driver = webdriver.Firefox(
    service=Service(GeckoDriverManager().install()),
    options=options
)

data = []

selector = "#main-container > div.ds-relative > div > div.ds-flex.ds-space-x-5 > div.ds-grow > div:nth-child(2) > div > div > div.ds-grid.lg\\:ds-grid-cols-3.ds-grid-cols-2.ds-gap-4.ds-mb-8"

for link in links:
    try:
        driver.get(link)

        # Wait for element (better than sleep)
        WebDriverWait(driver, 10).until(
            EC.presence_of_element_located((By.CSS_SELECTOR, selector))
        )

        elements = driver.find_elements(By.CSS_SELECTOR, selector)

        player_info = {}

        for el in elements:
            text = el.text.split("\n")

            for i in range(0, len(text)-1, 2):
                key = text[i]
                value = text[i+1]
                player_info[key] = value

        player_info['link'] = link
        data.append(player_info)

        print(f"✅ Scraped: {link}")

    except Exception as e:
        print(f"❌ Error: {link} -> {e}")

driver.quit()

# Save to CSV
final_df = pd.DataFrame(data)
final_df.to_csv("player_profile.csv", index=False)

print("🎯 Data saved successfully!")