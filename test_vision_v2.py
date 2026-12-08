import requests
import base64
import json
import time

IMAGE_PATH = "test-drawing.png"

with open(IMAGE_PATH, "rb") as f:
    image_data = base64.b64encode(f.read()).decode("utf-8")

prompt = """
Extract visible engineering dimensions from this image.

Return ONLY JSON in this format:

{
  "linear": [],
  "diameter": [],
  "radius": [],
  "angular": [],
  "tolerances": []
}

Rules:
- Copy dimension values exactly as visible.
- Preserve Ø, R, ± and degree symbols.
- Include complete values with tolerances.
- Do not extract drawing notes or reference labels.
- Do not guess unclear values.
- No explanations.
"""

payload = {
    "model": "qwen3-vl:4b",
    "messages": [
        {
            "role": "user",
            "content": prompt,
            "images": [image_data]
        }
    ],
    "think": False,
    "stream": False,
    "format": "json",
    "options": {
        "temperature": 0,
        "num_predict": 1536,
        "num_ctx": 4096
    }
}

start = time.time()

response = requests.post(
    "http://localhost:11434/api/chat",
    json=payload,
    timeout=400
)

data = response.json()

print("\nFINAL RESPONSE:")
print(data["message"].get("content"))

print("\nTHINKING LENGTH:")
print(len(data["message"].get("thinking", "")))

print("\nGENERATED TOKENS:")
print(data.get("eval_count"))

print("\nDONE REASON:")
print(data.get("done_reason"))

print("\nTOTAL TIME:")
print(round(time.time() - start, 2), "seconds")