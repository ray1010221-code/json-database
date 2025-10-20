import gradio as gr
from selenium.webdriver.chrome.service import Service
from webdriver_manager.chrome import ChromeDriverManager
from selenium.webdriver.chrome.options import Options
from selenium import webdriver
from selenium.webdriver.support.ui import Select
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.common.by import By
import time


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

# 新增縣市到區域的映射
COUNTY_TO_AREA = {
    "北部": ["基隆市", "臺北市", "新北市", "桃園市", "新竹縣", "新竹市", "宜蘭縣"],
    "中部": ["苗栗縣", "臺中市", "彰化縣", "南投縣", "雲林縣"],
    "南部": ["嘉義縣", "臺南市", "高雄市", "屏東縣"],
    "外島": ["澎湖縣", "金門縣", "連江縣"],
    "東部": ["花蓮縣", "臺東縣"]
}

# 建立一個反向查找字典，方便從縣市快速找到區域
AREA_LOOKUP = {
    county: area for area, counties in COUNTY_TO_AREA.items() for county in counties
}

COUNTY_ORDER = [
    "", "基隆市", "臺北市", "新北市", "桃園市", "新竹市", "新竹縣", "苗栗縣",
    "臺中市", "彰化縣", "南投縣", "雲林縣", "嘉義市", "嘉義縣", "臺南市",
    "高雄市", "屏東縣", "宜蘭縣", "花蓮縣", "臺東縣", "澎湖縣", "金門縣", "連江縣"
]

# 獲取所有縣市，並按照 COUNTY_ORDER 排序
all_counties = [county for county in COUNTY_ORDER if county in AIR_QUALITY_DATA]

# 獲取所有測站
all_sites = sorted(list(set(site for sites in AIR_QUALITY_DATA.values() for site in sites)))

# 根據選擇的縣市更新測站選項
def update_sites(county):
    if county in AIR_QUALITY_DATA:
        sites = AIR_QUALITY_DATA[county]
        return gr.update(choices=sites, value=sites[0] if sites else None)
    return gr.update(choices=[], value=None)

# AQI 函數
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




# 模擬吸入檢測功能
def inhalation_detection():
    return "吸入檢測結果：正常" # 這裡可以替換為實際的檢測邏輯

# 圖片上傳與顯示功能
def display_image(image):
    return image


with gr.Blocks(title="居家病理檢測") as demo:
    gr.Markdown("# 居家病理檢測")

    with gr.Tab("AI 檢測"):
        gr.Markdown("## AI 檢測：")
        gr.Markdown("### 這裡將放置 AI 檢測相關功能")
        
        with gr.Row():
            image_input = gr.Image(type="pil", label="上傳圖片")
            image_output = gr.Image(type="pil", label="顯示圖片")
        
        image_input.change(display_image, inputs=image_input, outputs=image_output)

    with gr.Tab("空氣品質檢測"):
        gr.Markdown("## 今日過敏情形：")
        gr.Markdown("### 空氣品質指標 (AQI) 查詢")
        
        county_input = gr.Dropdown(choices=all_counties, label="選擇縣市")
        #site_input = gr.Dropdown(choices=all_sites, label="選擇測站")
        site_input = gr.Dropdown(choices=[], label="選擇測站")

        aqi_output = gr.Textbox(label="AQI")
        pm25_output = gr.Textbox(label="PM2.5")
        
        aqi_button = gr.Button("查詢 AQI")
        ###################################
        county_input.change(update_sites, inputs=county_input, outputs=site_input)
        aqi_button.click(AQI, inputs=[county_input, site_input], outputs=[aqi_output, pm25_output], show_progress="full")

    with gr.Tab("吸入結果與過往紀錄"):
        gr.Markdown("## 吸入結果：")
        inhalation_output = gr.Textbox(label="吸入檢測結果")
        inhalation_button = gr.Button("吸入檢測")
        inhalation_button.click(inhalation_detection, outputs=inhalation_output)

        gr.Markdown("## 過往紀錄：")
        gr.Markdown("### 這裡將放置過往紀錄功能")


    with gr.Tab("病理日記"):
        gr.Markdown("## 病理日記：")
        gr.Markdown("### 這裡將放置病理日記功能")




demo.launch(share=True)