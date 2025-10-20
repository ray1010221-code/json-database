from selenium.webdriver.chrome.service import Service
from webdriver_manager.chrome import ChromeDriverManager
from selenium.webdriver.chrome.options import Options
from selenium import webdriver
from selenium.webdriver.support.ui import Select
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.common.by import By
import time

AREA_LOOKUP = {
    "基隆市": "北部空品區",
    "臺北市": "北部空品區",
    "新北市": "北部空品區",
    "桃園市": "北部空品區",
    "新竹市": "竹苗空品區",
    "新竹縣": "竹苗空品區",
    "苗栗縣": "竹苗空品區",
    "臺中市": "中部空品區",
    "彰化縣": "中部空品區",
    "南投縣": "中部空品區",
    "雲林縣": "中部空品區",
    "嘉義市": "雲嘉南空品區",
    "嘉義縣": "雲嘉南空品區",
    "臺南市": "雲嘉南空品區",
    "高雄市": "高屏空品區",
    "屏東縣": "高屏空品區",
    "宜蘭縣": "宜蘭空品區",
    "花蓮縣": "花東空品區",
    "臺東縣": "花東空品區",
    "澎湖縣": "離島空品區",
    "金門縣": "離島空品區",
    "連江縣": "離島空品區"
}

def AQI(county, site):
    if not county or not site:
        return "請先選擇縣市和測站", ""

    area = AREA_LOOKUP.get(county)

    chrome_options = Options()
    chrome_options.add_argument("--headless")
    chrome_options.add_argument("--disable-gpu")
    chrome_options.add_argument("--no-sandbox")

    driver = webdriver.Chrome(options=chrome_options)
    try:
        driver.get("https://airtw.moenv.gov.tw/CHT/EnvMonitoring/Central/CentralMonitoring.aspx")
        time.sleep(2)

        # 選空品區
        area_select = Select(driver.find_element(By.ID, "ddl_Area"))
        area_select.select_by_visible_text(area)
        time.sleep(0.5)

        # 選縣市
        county_select = Select(driver.find_element(By.ID, "ddl_County"))
        county_select.select_by_visible_text(county)
        time.sleep(0.5)

        # 選測站
        site_select = Select(driver.find_element(By.ID, "ddl_Site"))
        site_select.select_by_visible_text(site)
        time.sleep(0.5)

        # 點擊查詢 (修正 ID)
        query_btn = driver.find_element(By.ID, "btn_seach")
        query_btn.click()
        time.sleep(1)

        # 取得數據
        aqi_value = driver.find_element(By.ID, "AQI").text.strip()
        pm_25_value = driver.find_element(By.ID, "AVPM25").text.strip()

        return f"AQI: {aqi_value}", f"PM2.5: {pm_25_value}"

    finally:
        driver.quit()

a,b = AQI("宜蘭縣","冬山")
print(a,b)