from pandas import options
from selenium import webdriver
from selenium.webdriver.common.by import By
from webdriver_manager.microsoft import EdgeChromiumDriverManager
from selenium.webdriver.edge.service import Service
from selenium.webdriver.edge.options import Options
import time
import json

playerData = {}  # key-value : key - Age,value : 34
url="https://www.espncricinfo.com/cricketers/sam-curran-662973"
service = Service(EdgeChromiumDriverManager().install())
driver = webdriver.Edge(service=service, options=options)
driver.get(url)
gri d = driver.find_element(By.CSS_SELECTOR, "ds-grid lg:ds-grid-cols-3 ds-grid-cols-2 ds-gap-4 ds-mb-8")
leble = grid.find_elements(By.TAG_NAME,"p").text
value = grid.find_elements(By.TAG_NAME,"span").text

for block in blocks:
    label = block.find_element(By.TAG_NAME,"p").text
    value = 
    try:
        
        
    except:
        continue

    

# loop on cards ->>
print(cards)
for item in cards :





print("Final data ==>> ", playerData)
