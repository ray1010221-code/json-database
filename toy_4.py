import os
import mimetypes
from google import genai
from google.genai import types

client = genai.Client(api_key = 'AIzaSyAQGTDYYj5aP8MlrWR3gsWpzv8M6jjVApw')  # 建議用環境變數管理
place = str(input("你剛剛去過哪些地方？"))
food = str(input("吃過甚麼東西？"))
do = str(input("做過甚麼？"))
symptom = str(input("有甚麼症狀？"))

# 自動判斷 MIME type
def get_mime_type(file_path: str) -> str:
    mime, _ = mimetypes.guess_type(file_path)
    return mime if mime else "application/octet-stream"

# 把圖片清單轉成 contents
def build_image_parts(image_paths):
    parts = []
    for i, path in enumerate(image_paths):
        mime_type = get_mime_type(path)

        with open(path, "rb") as f:
            img_bytes = f.read()

        parts.append(types.Part.from_bytes(data=img_bytes, mime_type=mime_type))
    return parts


# 問問題
def ask_gemini(prompt, image_paths):
    contents = [prompt] + build_image_parts(image_paths)
    response = client.models.generate_content(
        model="gemini-2.5-flash",
        contents=contents
    )
    return response.text


# ===== 使用範例 =====
# ===== 路徑 =========
images = [
    r"C:\Users\Luge0\OneDrive\文件\python-training\hmm\image.jpg",
    r"C:\Users\Luge0\OneDrive\文件\python-training\hmm\image2.jpg"
]

# 兩張圖比較
print(ask_gemini(f"我剛剛去過{place}、吃過{food}、做過{do}，目前症狀有{symptom}。請你透過文字與圖片給我一個肯定的答覆，如果無法判斷，請回復：『我不確定，請給我更多圖片或更早的時間描述』，如果可以確定不是過敏情形請回復：『這不是過敏，可以再多加觀察或就醫』確定是什麼過敏症狀後請給我：『這是[什麼過敏]，是因為[吃了什麼、做了什麼]所以才過敏，你可以[解決辦法、抑制過敏的辦法]，當然這並不能保證你不需要去看病，若是後續愈發嚴重，請立即就醫。』[]中的詞語是替換的，如果圖片中的過敏情形十分嚴重，請回復：『您的症狀已十分嚴重，請您立即就醫！』」", images))

# 單張圖描述
print(ask_gemini(f"我剛剛去過{place}、吃過{food}、做過{do}，目前症狀有{symptom}。請你透過文字與圖片給我一個肯定的答覆，如果無法判斷，請回復：『我不確定，請給我更多圖片或更早的時間描述』，如果可以確定不是過敏情形請回復：『這不是過敏，可以再多加觀察或就醫』確定是什麼過敏症狀後請給我：『這是[什麼過敏]，是因為[吃了什麼、做了什麼]所以才過敏，你可以[解決辦法、抑制過敏的辦法]，當然這並不能保證你不需要去看病，若是後續愈發嚴重，請立即就醫。』[]中的詞語是替換的，如果圖片中的過敏情形十分嚴重，請回復：『您的症狀已十分嚴重，請您立即就醫！』」", [images[0]]))
