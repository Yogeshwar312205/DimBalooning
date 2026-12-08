
import ollama
import time
import json

MODEL = "qwen3-vl:4b"
IMAGE_PATH = "qwen_diagnostic/crop_7.png"

prompt = """
Extract visible engineering dimensions from this drawing.

Identify:
- Linear dimensions
- Diameter dimensions
- Radius dimensions
- Angular dimensions
- Tolerances

Return ONLY the result in this format:

{
  "linear": [],
  "diameter": [],
  "radius": [],
  "angular": [],
  "tolerances": []
}

Rules:
- Preserve exact values and symbols.
- Ignore part numbers and drawing notes.
- Do not guess.
- Use empty arrays for categories with no visible dimensions.
- Keep the answer concise.
"""

print("Starting inference...")

start = time.time()

response = ollama.chat(
    model=MODEL,
    messages=[
        {
            "role": "user",
            "content": prompt,
            "images": [IMAGE_PATH]
        }
    ],
    think=False,
    options={
        "num_predict": 512,
        "temperature": 0,
        "num_ctx": 4096
    }
)

elapsed = time.time() - start

message = response.message

result = {
    "answer": message.content or "",
    "thinking": getattr(message, "thinking", "") or "",
    "done_reason": response.done_reason,
    "time_seconds": round(elapsed, 2),
    "generated_tokens": response.eval_count,
    "prompt_tokens": response.prompt_eval_count
}

print("\n========== FINAL ANSWER ==========")
print(result["answer"])

print("\n========== PERFORMANCE ==========")
print(json.dumps(result, indent=4))

with open("qwen_fast_result.json", "w", encoding="utf-8") as f:
    json.dump(result, f, indent=4, ensure_ascii=False)

print("\nSaved: qwen_fast_result.json")
