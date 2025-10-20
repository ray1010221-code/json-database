#C:\Users\Luge0\OneDrive\文件\python-training\hmm
from selenium.webdriver.chrome.service import Service
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.support.ui import Select
from selenium.webdriver.common.by import By
import time
import requests
from bs4 import BeautifulSoup
import tkinter as tk
#import tkinter as tk


"""
country_1 = 北部空品區
country_2 = 竹苗空品區
country_3 = 中部空品區
country_4 = 雲嘉南空品區
country_5 = 高屏空品區
country_6 = 宜蘭空品區
country_7 = 花東空品區
country_8 = 其他
"""
area = ("北部空品區","竹苗空品區","中部空品區","雲嘉南空品區","高屏空品區","宜蘭空品區","花東空品區","其他")
country_1 = ("基隆市","台北市","新北市","桃園市")
country_2 = ("新竹縣","新竹市","苗栗縣")
country_3 = ("台中市","南投縣","彰化縣")
country_4 = ("雲林縣","嘉義市","嘉義縣","台南市")
country_5 = ("高雄市","屏東縣")
country_6 = ("宜蘭縣")
country_7 = ("花蓮縣","台東縣")
country_8 = ("澎湖縣","金門縣","連江縣")
#AQI
def AQI(area,county,site): 
    area = str(area)
    county = str(county)
    site = str(site)
    # 設定 Chrome 無頭模式 (不顯示視窗)
    chrome_options = Options()
    chrome_options.add_argument("--headless")       # 無頭模式
    chrome_options.add_argument("--disable-gpu")
    chrome_options.add_argument("--no-sandbox")
    driver = webdriver.Chrome(options=chrome_options) 
    try:
        # 打開網站
        driver.get("https://airtw.moenv.gov.tw/CHT/EnvMonitoring/Central/CentralMonitoring.aspx")
        time.sleep(2)  # 等待網頁載入
        # 選擇「空品區」 (找 select id)
        area_select = Select(driver.find_element(By.ID, "ddl_Area"))
        area_select.select_by_visible_text(area)
        time.sleep(1)
        # 選擇「測站名稱」
        site_select = Select(driver.find_element(By.ID, "ddl_County"))
        site_select.select_by_visible_text(county)
        time.sleep(1)
        site_select = Select(driver.find_element(By.ID, "ddl_Site"))
        site_select.select_by_visible_text(site)
        time.sleep(1)
        # 點擊查詢按鈕
        query_btn = driver.find_element(By.ID, "btn_seach")
        query_btn.click()
        time.sleep(3)
        # 取得 AQI 結果 (假設顯示在 id="ctl00_ContentPlaceHolder1_lbl_AQI")
        aqi_value = driver.find_element(By.ID, "AQI").text
        pm_25_value = driver.find_element(By.ID, "AVPM25").text
        print(site,"AQI:", aqi_value)
        print(site,"PM2.5：",pm_25_value)
        l = []
        l.append(aqi_value)
        l.append(pm_25_value)
        return(l)
    finally:
        driver.quit()

#root初始
root = tk.Tk()
root.title = ("居家病理檢測")
root.geometry("400x800")
root.configure(bg="#ffffff")


#canva
canvas_1 = tk.Canvas(root, width=394, height=80) 
canvas_1.place(x=2, y=70)  
rect = canvas_1.create_rectangle(3, 3, 393, 73, fill="#edc7ff")  
canvas_1.tag_lower(rect)

canvas_2 = tk.Canvas(root, width=394, height=180) 
canvas_2.place(x=2, y=150)  
rect = canvas_2.create_rectangle(3, 3, 393, 170, fill="#49d2ff")  
canvas_2.tag_lower(rect)

canvas_3 = tk.Canvas(root, width=394, height=180) 
canvas_3.place(x=2, y=325)  
rect = canvas_3.create_rectangle(3, 3, 393, 170, fill="#ff7ba2")  
canvas_3.tag_lower(rect)

canvas_4 = tk.Canvas(root, width=197, height = 130) 
canvas_4.place(x=2, y=500)  
rect = canvas_4.create_rectangle(3, 3, 196, 125, fill="#ffa1f4")  
canvas_4.tag_lower(rect)

canvas_5 = tk.Canvas(root, width=197, height = 130) 
canvas_5.place(x=200, y=500)  
rect = canvas_5.create_rectangle(3, 3, 196, 125, fill="#ffd268")  
canvas_5.tag_lower(rect)



#label
website = AQI("宜蘭空品區","宜蘭縣","宜蘭")
website_aqi = website[0]
website_pm_25 = website[1]
"""
label_1 = 居家病理檢測
label_2 = 今日過敏情形
label_3 = AI檢測
label_4 = 病理日記
label_5 = 過往紀錄
label_6 = 吸入結果
label_7 = 吸入結果的結果
label_8 = AQI
"""
label_1 = tk.Label(root,text = "居家病理檢測",font = ("Arial",18,"bold"),bg = "#ffffff")
label_1.place(x = 130,y = 30)
label_1.lift() 

label_2 = tk.Label(root,text = "今日過敏情形：",font = ("Arial",12,"bold"),bg = "#edc7ff")
label_2.place(x = 10,y = 80)
label_2.lift()

label_3 = tk.Label(root,text = "AI檢測：",font = ("Arial",12,"bold"),bg = "#49d2ff")
label_3.place(x = 10,y = 160)
label_3.lift()

label_4 = tk.Label(root,text = "病理日記：",font = ("Arial",12,"bold"),bg = "#ff7ba2")
label_4.place(x = 10,y = 335)
label_4.lift()

label_5 = tk.Label(root,text = "過往紀錄：",font = ("Arial",12,"bold"),bg = "#ffd268")
label_5.place(x = 210,y = 510)
label_5.lift()

label_6 = tk.Label(root,text = "吸入結果：",font = ("Arial",12,"bold"),bg = "#ffa1f4")
label_6.place(x = 10,y = 510)
label_6.lift()

# label_7 = tk.Label(root,text = pass,font = ("Arial",10,"bold"),bg = "#ffa1f4")
# label_7.place(x = 10,y = 535)
# label_7.lift()

label_8 = tk.Label(root,text = f"AQI:{website_aqi}",font = ("Arial",12,"bold"),bg = "#ffffff")
label_8.place(x = 10,y = 40)
label_8.lift()

label_9 = tk.Label(root,text = f"PM2.5:{website_pm_25}",font = ("Arial",12,"bold"),bg = "#ffffff")
label_9.place(x =300,y = 40)
label_9.lift()


#按鈕
def click():
    pass
button = tk.Button(root,text = "吸入檢測",command = click,bg = "#ffa1f4")
button.place(x = 10,y = 590)


root.mainloop()