import gradio as gr
import traceback
import time

from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.chrome.service import Service
from webdriver_manager.chrome import ChromeDriverManager

from selenium.webdriver.support.ui import Select, WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.common.by import By

# ---------- 資料（和你原本一樣） ----------
AIR_QUALITY_DATA = {
    "基隆市": ["基隆"],
    "臺北市": ["陽明", "士林", "大同", "中山", "松山", "萬華", "古亭"],
    "新北市": ["淡水", "富貴角", "林口", "菜寮", "新莊", "板橋", "土城", "新店"],
    "桃園市": ["大園", "觀音", "桃園", "平鎮", "龍潭"],
    "新竹市": ["新竹"],
    "新竹縣": ["湖口", "竹東"],
    "苗栗縣": ["苗栗", "三義"],
    "臺中市": ["豐原", "西屯", "忠明", "沙鹿", "文山", "大里"],
    "彰化縣": ["線西", "彰化", "二林"],
    "南投縣": ["埔里", "南投", "竹山"],
    "雲林縣": ["崙背", "麥寮", "斗六"],
    "嘉義市": ["嘉義"],
    "嘉義縣": ["新港", "朴子"],
    "臺南市": ["新營", "善化", "安南", "臺南", "美濃"],
    "高雄市": ["橋頭", "楠梓", "左營", "前金", "復興", "前鎮", "鳳山", "大寮", "小港", "林園"],
    "屏東縣": ["屏東", "潮州", "恆春"],
    "宜蘭縣": ["宜蘭", "冬山"],
    "花蓮縣": ["花蓮"],
    "臺東縣": ["臺東"],
    "澎湖縣": ["馬公"],
    "金門縣": ["金門"],
    "連江縣": ["馬祖"]
}

COUNTY_TO_AREA = {
    "北部空品區": ["基隆市", "臺北市", "新北市", "桃園市"],
    "中部空品區": ["臺中市", "彰化縣", "南投縣",],
    "竹苗空品區": ["新竹市","新竹縣","苗栗縣"],
    "雲嘉南空品區":["雲林縣","嘉義市","嘉義縣","台南市"]
    "外島空品區": ["澎湖縣", "金門縣", "連江縣"],
    "東部空品區": ["花蓮縣", "臺東縣"]
}
AREA_LOOKUP = {county: area for area, counties in COUNTY_TO_AREA.items() for county in counties}

COUNTY_ORDER = [
    "", "基隆市", "臺北市", "新北市", "桃園市", "新竹市", "新竹縣", "苗栗縣",
    "臺中市", "彰化縣", "南投縣", "雲林縣", "嘉義市", "嘉義縣", "臺南市",
    "高雄市", "屏東縣", "宜蘭縣", "花蓮縣", "臺東縣", "澎湖縣", "金門縣", "連江縣"
]
all_counties = [c for c in COUNTY_ORDER if c in AIR_QUALITY_DATA]
all_sites = sorted(list(set(site for sites in AIR_QUALITY_DATA.values() for site in sites)))

# ---------- 助手函式 ----------
def update_sites(county):
    if county in AIR_QUALITY_DATA:
        sites = AIR_QUALITY_DATA[county]
        if sites:
            return gr.update(choices=sites, value=sites[0])
        else:
            return gr.update(choices=[], value=None)
    return gr.update(choices=[], value=None)

def _try_find_text_by_ids(driver, ids):
    for id_ in ids:
        try:
            el = driver.find_element(By.ID, id_)
            text = el.text.strip()
            if text:
                return text
        except Exception:
            continue
    return None

# ---------- 穩健的 AQI 抓取函式 ----------
def AQI(county, site):
    """
    回傳 (aqi_text, pm25_text) 或若發生錯誤則回傳 (錯誤訊息, traceback)
    """
    if not county or not site:
        return "請先選擇縣市和測站", ""

    area = AREA_LOOKUP.get(county, "")

    chrome_options = Options()
    # 若要在開發時看到瀏覽器，把下面 headless 行註解掉
    chrome_options.add_argument("--headless=new")  # 或 "--headless"
    chrome_options.add_argument("--no-sandbox")
    chrome_options.add_argument("--disable-dev-shm-usage")
    chrome_options.add_argument("--window-size=1920,1080")
    chrome_options.add_argument("--disable-gpu")
    # 可依需要加入 --remote-debugging-port=9222

    # 使用 webdriver_manager 自動管理 chromedriver
    driver = None
    try:
        driver = webdriver.Chrome(service=Service(ChromeDriverManager().install()), options=chrome_options)
        wait = WebDriverWait(driver, 15)

        driver.get("https://airtw.moenv.gov.tw/CHT/EnvMonitoring/Central/CentralMonitoring.aspx")

        # 等待 area 下拉出現
        wait.until(EC.presence_of_element_located((By.ID, "ddl_Area")))
        # 選擇空品區（如果 area 為空，跳過）
        if area:
            area_elem = wait.until(EC.element_to_be_clickable((By.ID, "ddl_Area")))
            Select(area_elem).select_by_visible_text(area)

        # 選縣市
        county_elem = wait.until(EC.element_to_be_clickable((By.ID, "ddl_County")))
        Select(county_elem).select_by_visible_text(county)

        # 選測站（網站通常會動態更新 ddl_Site 的 option）
        site_elem = wait.until(EC.element_to_be_clickable((By.ID, "ddl_Site")))
        # 有時 JS 會先 render 空選項，稍等選項更新
        time.sleep(0.5)
        Select(site_elem).select_by_visible_text(site)

        # 找查詢按鈕：嘗試多種常見 ID 或文字
        query_btn = None
        candidate_btn_ids = ["btn_seach", "btn_search", "btn_Search", "btn_seach2"]
        for bid in candidate_btn_ids:
            try:
                query_btn = driver.find_element(By.ID, bid)
                break
            except Exception:
                query_btn = None
        if not query_btn:
            # 嘗試依按鈕上文字找
            try:
                query_btn = driver.find_element(By.XPATH, "//input[@type='button' and (contains(@value,'查詢') or contains(@value,'查詢資料'))]")
            except Exception:
                query_btn = None

        if not query_btn:
            # 若仍找不到，嘗試按 form 的第一個按鈕
            try:
                query_btn = driver.find_element(By.XPATH, "//input[@type='button' or @type='submit']")
            except Exception:
                query_btn = None

        if not query_btn:
            raise RuntimeError("找不到查詢按鈕 (btn)。網頁可能已變動，請檢查元素 ID 或開發者工具。")

        # 點擊查詢
        query_btn.click()

        # 等待結果區塊出現：嘗試幾組常見 ID
        aqi_candidates = ["AQI", "lblAQI", "ctl00_ContentPlaceHolder1_AQI"]
        pm25_candidates = ["AVPM25", "PM25", "lblPM25", "ctl00_ContentPlaceHolder1_AVPM25"]

        aqi_text = None
        pm25_text = None

        # 等待結果出現（最多等 10 秒）
        for _ in range(10):
            aqi_text = _try_find_text_by_ids(driver, aqi_candidates)
            pm25_text = _try_find_text_by_ids(driver, pm25_candidates)
            if aqi_text or pm25_text:
                break
            time.sleep(0.5)

        # 若仍抓不到，嘗試直接抓包含 AQI 的元素（最後手段）
        if not aqi_text:
            try:
                el = driver.find_element(By.XPATH, "//*[contains(text(),'AQI') or contains(text(),'空氣品質')]")
                aqi_text = el.text.strip()
            except Exception:
                aqi_text = None

        if not pm25_text:
            try:
                el = driver.find_element(By.XPATH, "//*[contains(text(),'PM2.5') or contains(text(),'細懸浮微粒')]")
                pm25_text = el.text.strip()
            except Exception:
                pm25_text = None

        if not aqi_text and not pm25_text:
            raise RuntimeError("查無 AQI/PM2.5 資料。可能是頁面結構改變或請求被阻擋。")

        return f"AQI: {aqi_text or 'N/A'}", f"PM2.5: {pm25_text or 'N/A'}"

    except Exception as e:
        tb = traceback.format_exc()
        # 回傳錯誤訊息與 traceback（方便你貼回來給我看）
        return f"發生錯誤: {str(e)}", tb
    finally:
        if driver:
            try:
                driver.quit()
            except Exception:
                pass

# ---------- 模擬吸入檢測 與 圖片顯示 ----------
def inhalation_detection():
    return "吸入檢測結果：正常"

def display_image(image):
    return image

# ---------- Gradio UI ----------
with gr.Blocks(title="居家病理檢測") as demo:
    gr.Markdown("# 居家病理檢測")

    with gr.Tab("AI 檢測"):
        gr.Markdown("## AI 檢測：")
        with gr.Row():
            image_input = gr.Image(type="pil", label="上傳圖片")
            image_output = gr.Image(type="pil", label="顯示圖片")
        image_input.change(display_image, inputs=image_input, outputs=image_output)

    with gr.Tab("空氣品質檢測"):
        gr.Markdown("## 今日過敏情形：")
        county_input = gr.Dropdown(choices=all_counties, label="選擇縣市")
        site_input = gr.Dropdown(choices=[], label="選擇測站")
        aqi_output = gr.Textbox(label="AQI")
        pm25_output = gr.Textbox(label="PM2.5")
        aqi_button = gr.Button("查詢 AQI")

        county_input.change(update_sites, inputs=county_input, outputs=site_input)
        aqi_button.click(AQI, inputs=[county_input, site_input], outputs=[aqi_output, pm25_output], show_progress=True)

    with gr.Tab("吸入結果與過往紀錄"):
        inhalation_output = gr.Textbox(label="吸入檢測結果")
        inhalation_button = gr.Button("吸入檢測")
        inhalation_button.click(inhalation_detection, outputs=inhalation_output)
        gr.Markdown("## 過往紀錄：\n### 這裡將放置過往紀錄功能")

    with gr.Tab("病理日記"):
        gr.Markdown("## 病理日記：\n### 這裡將放置病理日記功能")

demo.launch(share=True)
