import base64
import requests
import json
import time

MODEL = "glm-ocr"
IMAGE_PATH = "test-d3.png"

with open(IMAGE_PATH, "rb") as f:
    image_base64 = base64.b64encode(f.read()).decode("utf-8")

prompt = """
Read every dimension and tolerance visible in this engineering drawing crop.

Preserve the exact text and symbols.
Examples:
27.5±0.15
37.5±0.2
Ø95
R12.5
20

Do not calculate, correct, or invent values.
Return only the text that is actually visible.
If a character is unclear, mark it as unclear.
"""

payload = {
    "model": MODEL,
    "messages": [
        {
            "role": "user",
            "content": prompt,
            "images": [image_base64]
        }
    ],
    "stream": False,
    "options": {
        "temperature": 0,
        "num_predict": 512
    }
}

start = time.time()

response = requests.post(
    "http://localhost:11434/api/chat",
    json=payload,
    timeout=300
)

response.raise_for_status()
result = response.json()

print("\n--- EXTRACTED TEXT ---")
print(result.get("message", {}).get("content", ""))

print("\n--- TIMING ---")
print(f"Elapsed: {time.time() - start:.2f} seconds")

print("\n--- RESPONSE STATUS ---")
print("Done reason:", result.get("done_reason"))