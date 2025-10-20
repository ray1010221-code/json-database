from cryptography.fernet import Fernet
import json

# 產生 key（實務上要儲存這把 key）
key = Fernet.generate_key()
f = Fernet(key)

data = {"name": "Ray", "age": 30}
plaintext = json.dumps(data).encode()

# 加密（Fernet 自動處理 nonce + timestamp + HMAC）
ciphertext = f.encrypt(plaintext)   # 回傳 bytes（通常會看起來像亂碼）
print("存到雲端的內容（base64 bytes）:", ciphertext)

# 解密（只需要同一把 key）
restored = f.decrypt(ciphertext)
print("解密後明文：", restored.decode())
