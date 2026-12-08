import ollama
import os
import time

image_path = r"D:\DimBalooning\test-drawing2.png"

if not os.path.exists(image_path):
    raise FileNotFoundError(image_path)

prompt = """
Inspect this engineering drawing.

Extract all clearly readable dimension values.

Return only a concise list of values.
Do not explain your reasoning.
Do not include part numbers or drawing notes.
Do not invent values.
"""

start = time.time()

response = ollama.chat(
    model="qwen3-vl:4b",
    messages=[
        {
            "role": "user",
            "content": prompt,
            "images": [image_path]
        }
    ],
    think=False,
    options={
        "num_predict": 2048,
        "temperature": 0
    }
)

print("\nFINAL ANSWER:")
print(repr(response.message.content))

print("\nTHINKING LENGTH:",
      len(response.message.thinking or ""))

print("GENERATED TOKENS:", response.eval_count)
print("DONE REASON:", response.done_reason)
print("TIME:", round(time.time() - start, 2), "seconds")