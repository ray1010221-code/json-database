# # import tkinter as tk


# # root = tk.Tk()
# # root.title = ("my first tkinter")
# # root.geometry("800x600")

# # label = tk.Label(root , text = "hello")
# # label.pack(side="top", fill="x")

# # def click():
# #     label.config(text = "按鈕被按下了")

# # button = tk.Button(root,text = "不要按我",command=click)
# # button.pack(side="top", fill="x")

# # root.mainloop()
# import gradio as gr

# # --- AI 處理函式 ---
# def get_gemini_response(image, place, action, food):
#     # 這裡放你要呼叫 Gemini API 或 AI 處理邏輯
#     # 我先放個假範例：
#     result = f"地點: {place}\n動作: {action}\n食物: {food}\n圖片: {type(image)}"
#     return result

# # --- 建立 Gradio 介面 ---
# with gr.Blocks() as demo:
#     gr.Markdown("## 🧠 AI 偵測系統")

#     # 輸入區域
#     image_input = gr.Image(label="上傳圖片")
#     description_places = gr.Textbox(label="地點描述")
#     description_actions = gr.Textbox(label="動作描述")
#     description_food = gr.Textbox(label="食物描述")

#     # 輸出區域
#     ai_output = gr.Textbox(label="AI 輸出結果")

#     # 按鈕
#     ai_detect_button = gr.Button("🔍 偵測")

#     # 綁定事件（就是你那段）
#     ai_detect_button.click(
#         get_gemini_response,
#         inputs=[image_input, description_places, description_actions, description_food],
#         outputs=ai_output,
#         show_progress="full"
#     )

# # --- 啟動應用 ---
# demo.launch()

from dotenv import load_dotenv
import os

env_path = os.path.join(os.path.dirname(__file__), ".env")
load_dotenv(env_path)
print(os.getenv("GOOGLE_API_KEY"))

