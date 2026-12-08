
import ollama
from PIL import Image
import os
import time
import json

# ==================================================
# CONFIGURATION
# ==================================================

MODEL = "qwen3-vl:4b"

IMAGE_PATH = r"D:\DimBalooning\test-drawing.png"

OUTPUT_DIR = "qwen_3x3_optimized"

ROWS = 3
COLS = 3
OVERLAP = 100

NUM_PREDICT = 512
NUM_CTX = 4096

# ==================================================
# CREATE OUTPUT DIRECTORY
# ==================================================

os.makedirs(OUTPUT_DIR, exist_ok=True)

if not os.path.exists(IMAGE_PATH):
    raise FileNotFoundError(f"Image not found: {IMAGE_PATH}")

# ==================================================
# LOAD IMAGE
# ==================================================

image = Image.open(IMAGE_PATH).convert("RGB")

width, height = image.size

print(f"Image size: {width} x {height}")
print(f"Model: {MODEL}")
print(f"Total crops: {ROWS * COLS}")

# ==================================================
# GENERATE 3x3 CROP COORDINATES
# ==================================================

crop_regions = []

for row in range(ROWS):
    for col in range(COLS):

        x1 = max(0, col * width // COLS - OVERLAP)
        y1 = max(0, row * height // ROWS - OVERLAP)

        x2 = min(width, (col + 1) * width // COLS + OVERLAP)
        y2 = min(height, (row + 1) * height // ROWS + OVERLAP)

        crop_regions.append((x1, y1, x2, y2))

# ==================================================
# EXTRACTION PROMPT
# ==================================================

PROMPT = """
Extract all clearly visible engineering dimensions.

Categories:
- Linear dimensions
- Diameter dimensions
- Radius dimensions
- Angular dimensions
- Tolerances

Return ONLY valid JSON in this format:

{
  "linear": [],
  "diameter": [],
  "radius": [],
  "angular": [],
  "tolerances": []
}

Rules:
- Preserve exact numerical values and symbols.
- Include tolerance values with their dimensions.
- Ignore part numbers and drawing notes.
- Do not invent dimensions.
- Use empty arrays when a category has no visible dimensions.
- Do not provide explanations or reasoning.
"""

# ==================================================
# PROCESS CROPS
# ==================================================

all_results = []

total_start = time.time()

for i, region in enumerate(crop_regions):

    print("\n" + "=" * 55)
    print(f"PROCESSING CROP {i + 1}/9")
    print("=" * 55)

    crop = image.crop(region)

    crop_path = os.path.join(
        OUTPUT_DIR,
        f"crop_{i + 1}.png"
    )

    crop.save(crop_path)

    start = time.time()

    try:

        response = ollama.chat(
            model=MODEL,
            messages=[
                {
                    "role": "user",
                    "content": PROMPT,
                    "images": [crop_path]
                }
            ],
            think=False,
            options={
                "num_predict": NUM_PREDICT,
                "temperature": 0,
                "num_ctx": NUM_CTX
            }
        )

        message = response.message

        answer = message.content or ""

        thinking = getattr(message, "thinking", "") or ""

        done_reason = getattr(
            response,
            "done_reason",
            "unknown"
        )

        generated_tokens = getattr(
            response,
            "eval_count",
            0
        )

        prompt_tokens = getattr(
            response,
            "prompt_eval_count",
            0
        )

        # Attempt JSON parsing
        parsed_json = None
        json_status = "INVALID"

        try:
            parsed_json = json.loads(answer)
            json_status = "VALID"

        except json.JSONDecodeError:
            pass

        elapsed = time.time() - start

        result = {
            "crop_number": i + 1,
            "coordinates": region,
            "answer": answer,
            "parsed_json": parsed_json,
            "json_status": json_status,
            "thinking": thinking,
            "done_reason": done_reason,
            "time_seconds": round(elapsed, 2),
            "prompt_tokens": prompt_tokens,
            "generated_tokens": generated_tokens
        }

    except Exception as e:

        elapsed = time.time() - start

        result = {
            "crop_number": i + 1,
            "coordinates": region,
            "answer": "",
            "parsed_json": None,
            "json_status": "ERROR",
            "error": str(e),
            "time_seconds": round(elapsed, 2)
        }

    all_results.append(result)

    # Save progress after every crop
    progress_path = os.path.join(
        OUTPUT_DIR,
        "all_results.json"
    )

    with open(progress_path, "w", encoding="utf-8") as f:
        json.dump(
            all_results,
            f,
            indent=4,
            ensure_ascii=False
        )

    # Display crop result
    print("\nEXTRACTED RESULT:")
    print(result["answer"] or "EMPTY RESPONSE")

    print("\nJSON STATUS:", result["json_status"])
    print("DONE REASON:", result.get("done_reason", "N/A"))
    print("TIME:", result["time_seconds"], "seconds")
    print("GENERATED TOKENS:", result.get("generated_tokens", 0))

# ==================================================
# FINAL SUMMARY
# ==================================================

total_time = time.time() - total_start

successful = sum(
    1 for r in all_results
    if r["json_status"] == "VALID"
)

empty = sum(
    1 for r in all_results
    if not r["answer"]
)

print("\n" + "=" * 55)
print("FINAL SUMMARY")
print("=" * 55)

print("Total crops:", len(all_results))
print("Valid JSON responses:", successful)
print("Empty responses:", empty)
print("Failed/invalid responses:", len(all_results) - successful)
print("Total time:", round(total_time / 60, 2), "minutes")

print(
    "Average time:",
    round(total_time / len(all_results), 2),
    "seconds per crop"
)

print("\nResults saved in:", OUTPUT_DIR)
print("Combined JSON: all_results.json")
