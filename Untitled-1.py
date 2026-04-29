from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.service import Service
from webdriver_manager.chrome import ChromeDriverManager
import time
from webdriver_manager.firefox import GeckoDriverManager
import pandas as pd

# 🔹 Setup driver
service = Service(GeckoDriverManager().install())
driver = webdriver.Firefox(service=service)

# 🔹 Open website (replace with your URL)
url = "https://www.espncricinfo.com/cricketers/naseem-shah-1158088"
driver.get(url)

time.sleep(5)  # wait for page load

# 🔹 Step 1: Find all blocks
blocks = driver.find_element(By.CSS_SELECTOR, ".ds-grid.lg\\:ds-grid-cols-3.ds-grid-cols-2.ds-gap-4.ds-mb-8")

data = []

# 🔹 Step 2: Loop through blocks
for block in blocks:
    try:
        # Extract label (<p>)
        label = block.find_elements(By.TAG_NAME, "p").text.strip()
        
        # Extract value (<span>)
        value = block.find_elements(By.TAG_NAME, "span").text.strip()
        
        # Store data
        data.append({
            "Field": label,
            "Value": value
        })
        
    except:
        continue

# 🔹 Convert to DataFrame
df = pd.DataFrame(data)

# 🔹 Print output
print(df)

# 🔹 Close browser
driver.quit()