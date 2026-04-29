from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.firefox.service import Service
from webdriver_manager.firefox import GeckoDriverManager
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
import pandas as pd

# 🔹 Setup Firefox driver
service = Service(GeckoDriverManager().install())
driver = webdriver.Firefox(service=service)

# 🔹 Open website
url = "https://www.espncricinfo.com/cricketers/naseem-shah-1158088"
driver.get(url)

wait = WebDriverWait(driver, 10)

# 🔹 Step 1: Get all data blocks (IMPORTANT FIX)
blocks = wait.until(
    EC.presence_of_all_elements_located((By.CSS_SELECTOR, ".ds-grid.lg\\:ds-grid-cols-3.ds-grid-cols-2.ds-gap-4.ds-mb-8"))
)

data = []

# 🔹 Step 2: Loop through blocks
for block in blocks:
    try:
        # ✅ correct (single element)
        label = block.find_element(By.TAG_NAME, "p").text.strip()
        value = block.find_element(By.TAG_NAME, "span").text.strip()

        data.append({
            "Field": label,
            "Value": value
        })

    except:
        continue

# 🔹 Convert to DataFrame
df = pd.DataFrame(data)

print(df)

driver.quit()