from google import genai
from google.genai import types

client = genai.Client(api_key = 'AIzaSyAQGTDYYj5aP8MlrWR3gsWpzv8M6jjVApw')

# Upload the first image
image1_path = r"C:\Users\Luge0\OneDrive\文件\python-training\hmm\image.jpg"
uploaded_file = client.files.upload(file=image1_path)

# Prepare the second image as inline data
image2_path = r"C:\Users\Luge0\OneDrive\文件\python-training\hmm\image2.jpg"
with open(image2_path, 'rb') as f:
    img2_bytes = f.read()

# Create the prompt with text and multiple images
response = client.models.generate_content(

    model="gemini-2.5-flash",
    contents=[
        "這啥意思?",
        uploaded_file,  # Use the uploaded file reference
        types.Part.from_bytes(
            data=img2_bytes,
            mime_type='image/jpeg'
        )
    ]
)

print(response.text)