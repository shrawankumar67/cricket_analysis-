import time, logging
import pandas as pd
from selenium import webdriver
from selenium.webdriver.firefox.service import Service
from selenium.webdriver.firefox.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException
from webdriver_manager.firefox import GeckoDriverManager

# CONFIG
BASE_URL = "https://www.espncricinfo.com"
MATCH_URL = f"{BASE_URL}/records/tournament/team-match-results/icc-men-s-t20-world-cup-2022-23-14450"

logging.basicConfig(level=logging.INFO, format="%(asctime)s  %(levelname)s  %(message)s")
log = logging.getLogger(__name__)


# DRIVER
def make_driver():
    options = Options()
    driver = webdriver.Firefox(
        service=Service(GeckoDriverManager().install()),
        options=options
    )
    driver.set_window_size(1400, 900)
    return driver


def wait_tables(driver):
    WebDriverWait(driver, 20).until(
        EC.presence_of_all_elements_located((By.CSS_SELECTOR, "table"))
    )


def dismiss_consent(driver):
    try:
        btn = WebDriverWait(driver, 5).until(
            EC.element_to_be_clickable((By.ID, "onetrust-accept-btn-handler"))
        )
        btn.click()
    except:
        pass


# SAFE CLICK (fixes stale issue)
def safe_click(driver, xpath):
    try:
        el = WebDriverWait(driver, 10).until(
            EC.element_to_be_clickable((By.XPATH, xpath))
        )
        driver.execute_script("arguments[0].click();", el)
        time.sleep(2)
    except:
        pass


# STEP 1: MATCH TABLE
def scrape_matches(driver):
    driver.get(MATCH_URL)
    time.sleep(3)
    dismiss_consent(driver)

    wait_tables(driver)
    rows = driver.find_elements(By.CSS_SELECTOR, "table tbody tr")

    data = []
    for row in rows:
        cols = row.find_elements(By.TAG_NAME, "td")
        if len(cols) < 7:
            continue

        try:
            link = cols[6].find_element(By.TAG_NAME, "a").get_attribute("href")
        except:
            link = ""

        data.append({
            "team1": cols[0].text,
            "team2": cols[1].text,
            "winner": cols[2].text,
            "ground": cols[4].text,
            "date": cols[5].text,
            "match_id": cols[6].text,
            "url": link
        })

    return pd.DataFrame(data)


# STEP 2: SCORECARD
def scrape_scorecard(driver, url, match, match_id):
    driver.get(url)
    time.sleep(3)
    dismiss_consent(driver)

    # SAFE scorecard click (fix)
    safe_click(driver, "//a[contains(text(),'Scorecard')]")

    wait_tables(driver)
    tables = driver.find_elements(By.CSS_SELECTOR, "table")

    batting, bowling = [], []
    current_team = ""

    for table in tables:
        headers = [th.text.lower() for th in table.find_elements(By.TAG_NAME, "th")]

        # detect team name
        try:
            heading = table.find_element(
                By.XPATH, "ancestor::div[contains(@class,'innings')]//h2"
            ).text
            current_team = heading.split("(")[0].strip()
        except:
            pass

        # -------- BATTING --------
        if {"r", "b"}.issubset(set(headers)):
            pos = 1
            rows = table.find_elements(By.CSS_SELECTOR, "tbody tr")

            for r in rows:
                tds = r.find_elements(By.TAG_NAME, "td")
                if len(tds) < 7:
                    continue

                name = tds[0].text.strip()
                if not name or "extras" in name.lower() or "total" in name.lower():
                    continue

                try:
                    batting.append({
                        "match": match,
                        "team": current_team,
                        "pos": pos,
                        "batsman": name,
                        "runs": int(tds[2].text),
                        "balls": int(tds[3].text),
                        "4s": int(tds[5].text),
                        "6s": int(tds[6].text),
                        "match_id": match_id
                    })
                    pos += 1
                except:
                    continue

        # -------- BOWLING --------
        elif any(h in headers for h in ["o", "overs"]) and \
             any(h in headers for h in ["w", "wkts", "wickets"]):

            rows = table.find_elements(By.CSS_SELECTOR, "tbody tr")

            for r in rows:
                tds = r.find_elements(By.TAG_NAME, "td")
                if len(tds) < 5:
                    continue

                name = tds[0].text.strip()
                if not name:
                    continue

                try:
                    bowling.append({
                        "match": match,
                        "bowling_team": f"vs {current_team}",
                        "bowler": name,
                        "overs": float(tds[1].text),
                        "runs": int(tds[3].text),
                        "wickets": int(tds[4].text),
                        "economy": float(tds[5].text) if len(tds) > 5 else 0,
                        "match_id": match_id
                    })
                except:
                    continue

    return batting, bowling


# MAIN
def main():
    driver = make_driver()

    all_batting = []
    all_bowling = []

    try:
        df = scrape_matches(driver)

        for _, row in df.iterrows():
            if not row["url"]:
                continue

            match = f"{row['team1']} vs {row['team2']}"
            log.info(f"Processing: {match}")

            bat, bowl = scrape_scorecard(driver, row["url"], match, row["match_id"])

            all_batting.extend(bat)
            all_bowling.extend(bowl)

        # SAVE FILES
        df.to_csv("matches.csv", index=False)

        if all_batting:
            pd.DataFrame(all_batting).to_csv("batting.csv", index=False)
        else:
            print("⚠️ No batting data")

        if all_bowling:
            pd.DataFrame(all_bowling).to_csv("bowling.csv", index=False)
        else:
            print("⚠️ No bowling data")

        print("✅ ALL FILES SAVED SUCCESSFULLY")

    finally:
        input("Press Enter to close...")
        driver.quit()


if __name__ == "__main__":
    main()