"""GLM-OCR extraction for dimensions in raster PDF pages."""

import base64
import json
import math
import os
import re
import urllib.error
import urllib.request
from typing import Any, Dict, List, Tuple

import fitz


MODEL_NAME = os.getenv("OLLAMA_DIMENSION_MODEL", "glm-ocr")
DEFAULT_DPI = 300
DEFAULT_TIMEOUT_SECONDS = float(os.getenv("OLLAMA_TIMEOUT_SECONDS", "45"))
GRID_SIZE = 4
GRID_OVERLAP_RATIO = 0.18
OCR_MIN_CONFIDENCE = 0.20
MAX_CROP_PIXELS = int(os.getenv("OLLAMA_MAX_CROP_PIXELS", "1200"))
_LOCAL_BOX_READER = None

_PROMPT = """Inspect this engineering drawing crop and extract every clearly visible dimension
callout, including small values near extension lines, arrows, holes, sections, and tolerances.
Pay special attention to rotated angular callouts such as 152.6°, 116.7°, and 50.8°, stacked
plus/minus tolerances, reference dimensions in parentheses, diameter/radius symbols, and
thread callouts. Read text in all orientations.
Return one JSON object only with this shape: dimensions is an array of objects containing
text (string), type (linear, diameter, radius, angular, tolerance, reference, or thread),
bbox (four actual integer pixel coordinates relative to this crop), and confidence (0 to 1).
Preserve decimal places, signs, +/- or ±, Ø, R, degree symbols, parentheses, thread notation,
and units. Do not include notes, part numbers, labels, grid references, or balloon numbers.
Use an empty dimensions array when no dimension is visible. Do not add any text before or after
the JSON object."""


class LocalAIExtractionError(RuntimeError):
    """Raised when the local Ollama extraction cannot produce valid results."""


def _local_text_boxes(image_bytes: bytes) -> List[Tuple[str, List[float]]]:
    """Locate GLM-recognized text with local CPU OCR when GLM omits usable boxes."""
    global _LOCAL_BOX_READER
    try:
        import cv2
        import easyocr
        import numpy as np
    except ImportError:
        return []
    try:
        if _LOCAL_BOX_READER is None:
            _LOCAL_BOX_READER = easyocr.Reader(["en"], gpu=False, verbose=False)
        image = cv2.imdecode(np.frombuffer(image_bytes, dtype=np.uint8), cv2.IMREAD_COLOR)
        if image is None:
            return []
        detections = _LOCAL_BOX_READER.readtext(image, detail=1, paragraph=False)
    except (OSError, RuntimeError):
        return []
    boxes = []
    for points, text, confidence in detections:
        if confidence < 0.20 or not isinstance(text, str) or not text.strip():
            continue
        xs = [float(point[0]) for point in points]
        ys = [float(point[1]) for point in points]
        boxes.append((text.strip(), [min(xs), min(ys), max(xs), max(ys)]))
    return boxes


def _box_matches_text(model_text: str, ocr_text: str) -> bool:
    normalise = lambda value: re.sub(r"[^A-Z0-9.()+\-±Ø°]", "", value.upper())
    model_value = normalise(model_text)
    ocr_value = normalise(ocr_text)
    if not model_value or not ocr_value:
        return False
    if model_value == ocr_value:
        return True
    model_digits = re.sub(r"[^0-9.]", "", model_value)
    ocr_digits = re.sub(r"[^0-9.]", "", ocr_value)
    return bool(model_digits and model_digits == ocr_digits)


def _repair_text_encoding(value: str) -> str:
    """Repair UTF-8 engineering symbols that a model returned as Latin-1 text."""
    value = value.replace("â", "Ø").replace("â", "-")
    if not any(marker in value for marker in ("Ã", "Â", "â")):
        return value
    try:
        repaired = value.encode("latin-1").decode("utf-8")
    except (UnicodeEncodeError, UnicodeDecodeError):
        return value
    return repaired if repaired else value


def _normalise_dimension_text(value: str, dimension_type: str) -> str:
    value = _repair_text_encoding(value)
    if "\ufffd" not in value:
        return value
    if dimension_type == "diameter" and value.startswith("\ufffd"):
        value = "Ø" + value[1:]
    if dimension_type in {"diameter", "tolerance", "linear", "reference", "thread"}:
        value = value.replace("\ufffd", "±")
    return value


def _grid_regions(width: int, height: int) -> List[Tuple[int, int, int, int]]:
    """Return a 3x3 grid with overlap, ordered row by row."""
    overlap_x = int(width * GRID_OVERLAP_RATIO)
    overlap_y = int(height * GRID_OVERLAP_RATIO)
    regions = []
    for row in range(GRID_SIZE):
        for col in range(GRID_SIZE):
            x0 = max(0, col * width // GRID_SIZE - overlap_x)
            y0 = max(0, row * height // GRID_SIZE - overlap_y)
            x1 = min(width, (col + 1) * width // GRID_SIZE + overlap_x)
            y1 = min(height, (row + 1) * height // GRID_SIZE + overlap_y)
            regions.append((x0, y0, x1, y1))
    return regions


def _ollama_url() -> str:
    host = os.getenv("OLLAMA_HOST", "http://127.0.0.1:11434").rstrip("/")
    if not host.startswith(("http://", "https://")):
        host = "http://" + host
    return host + "/api/chat"


def _call_ollama(image_bytes: bytes, timeout_seconds: float) -> str:
    payload = {
        "model": MODEL_NAME,
        "stream": False,
        "think": False,
        "messages": [
            {
                "role": "user",
                "content": _PROMPT,
                "images": [base64.b64encode(image_bytes).decode("ascii")],
            }
        ],
        "options": {
            "temperature": 0,
            "seed": int(os.getenv("OLLAMA_DIMENSION_SEED", "42")),
            "num_predict": 2048,
        },
    }
    request = urllib.request.Request(
        _ollama_url(),
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=timeout_seconds) as response:
            response_data = json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        try:
            detail = exc.read().decode("utf-8", errors="replace").strip()
        except OSError:
            detail = ""
        suffix = f": {detail[:300]}" if detail else ""
        raise LocalAIExtractionError(
            f"Ollama rejected the crop request with HTTP {exc.code}{suffix}"
        ) from exc
    except urllib.error.URLError as exc:
        raise LocalAIExtractionError(
            f"Unable to connect to local Ollama at {_ollama_url()}: {exc.reason}"
        ) from exc
    except TimeoutError as exc:
        raise LocalAIExtractionError("Ollama dimension extraction timed out") from exc
    except json.JSONDecodeError as exc:
        raise LocalAIExtractionError("Ollama returned an invalid response") from exc
    except OSError as exc:
        raise LocalAIExtractionError(f"Ollama request failed: {exc}") from exc

    if not isinstance(response_data, dict):
        raise LocalAIExtractionError("Ollama returned an invalid response object")
    message = response_data.get("message")
    content = message.get("content") if isinstance(message, dict) else None
    if not isinstance(content, str) or not content.strip():
        raise LocalAIExtractionError("Ollama response did not contain message content")
    return content


def _parse_response(content: str) -> List[Dict[str, Any]]:
    """Parse and validate the model's JSON dimensions."""
    candidate = content.strip()
    fenced = re.search(r"```(?:json)?\s*(.*?)\s*```", candidate, re.IGNORECASE | re.DOTALL)
    if fenced:
        candidate = fenced.group(1).strip()
    elif not candidate.startswith("{"):
        start = candidate.find("{")
        end = candidate.rfind("}")
        if start >= 0 and end > start:
            candidate = candidate[start:end + 1]
    candidate = re.sub(r"(\])\s*\]\s*}", r"\1}", candidate)
    candidate = re.sub(r"([{\[,]\s*)(x|y)\s*\"", r'\1"\2"', candidate)
    try:
        parsed, _ = json.JSONDecoder().raw_decode(candidate)
    except json.JSONDecodeError as exc:
        raise LocalAIExtractionError("Ollama returned invalid dimension JSON") from exc

    dimensions = parsed.get("dimensions") if isinstance(parsed, dict) else None
    if not isinstance(dimensions, list):
        raise LocalAIExtractionError("Ollama JSON is missing a dimensions list")

    validated = []
    invalid_count = 0
    for item in dimensions:
        if not isinstance(item, dict):
            invalid_count += 1
            continue
        text = item.get("text")
        dimension_type = item.get("type")
        bbox = item.get("bbox")
        if dimension_type == "dimension":
            dimension_type = "diameter" if isinstance(text, str) and (
                "Ø" in text or "⌀" in text
            ) else "linear"
        if bbox is None:
            bbox = [0.0, 0.0, 0.0, 0.0]
        if (
            isinstance(bbox, list)
            and len(bbox) == 2
            and all(
                (isinstance(point, list) and len(point) == 2)
                or (isinstance(point, dict) and {"x", "y"} <= set(point))
                for point in bbox
            )
        ):
            first = bbox[0] if isinstance(bbox[0], list) else [bbox[0]["x"], bbox[0]["y"]]
            second = bbox[1] if isinstance(bbox[1], list) else [bbox[1]["x"], bbox[1]["y"]]
            bbox = [first[0], first[1], second[0], second[1]]
        if (
            not isinstance(text, str)
            or not text.strip()
            or dimension_type not in {
                "linear", "diameter", "radius", "angular", "tolerance", "reference", "thread"
            }
            or not isinstance(bbox, list)
            or len(bbox) != 4
        ):
            invalid_count += 1
            continue
        if any(isinstance(value, str) for value in bbox):
            invalid_count += 1
            continue
        try:
            coords = [float(value) for value in bbox]
        except (TypeError, ValueError):
            invalid_count += 1
            continue
        if not all(math.isfinite(value) for value in coords):
            invalid_count += 1
            continue
        confidence = item.get("confidence", 0.75)
        try:
            confidence = float(confidence)
        except (TypeError, ValueError):
            confidence = 0.75
        if not math.isfinite(confidence):
            confidence = 0.75
        validated.append({
            "text": _normalise_dimension_text(text.strip(), dimension_type),
            "type": dimension_type,
            "bbox": coords,
            "estimated_bbox": coords[2] <= coords[0] or coords[3] <= coords[1],
            "confidence": max(0.0, min(1.0, confidence)),
        })
    if invalid_count and not validated:
        raise LocalAIExtractionError("Ollama returned no valid dimension entries")
    return validated


def _is_duplicate(first: Dict[str, Any], second: Dict[str, Any]) -> bool:
    first_text = first.get("text", first.get("dimensionText", ""))
    second_text = second.get("text", second.get("dimensionText", ""))
    normalise = lambda value: re.sub(r"\s+", "", value).replace("⌀", "Ø").upper()
    same_text = normalise(first_text) == normalise(second_text)
    same_value = (
        first.get("nominalValue") is not None
        and first.get("nominalValue") == second.get("nominalValue")
        and first.get("type", first.get("dimensionType", "")).lower()
        == second.get("type", second.get("dimensionType", "")).lower()
    )
    if not same_text and not same_value:
        return False
    first_bbox = first["bbox"]
    second_bbox = second["bbox"]
    first_center = ((first_bbox[0] + first_bbox[2]) / 2, (first_bbox[1] + first_bbox[3]) / 2)
    second_center = ((second_bbox[0] + second_bbox[2]) / 2, (second_bbox[1] + second_bbox[3]) / 2)
    first_size = max(first_bbox[2] - first_bbox[0], first_bbox[3] - first_bbox[1])
    second_size = max(second_bbox[2] - second_bbox[0], second_bbox[3] - second_bbox[1])
    proximity = max(18.0, min(first_size, second_size) * 1.5)
    return (
        abs(first_center[0] - second_center[0]) <= proximity
        and abs(first_center[1] - second_center[1]) <= proximity
    )


def extract_page_dimensions(
    page: fitz.Page,
    timeout_seconds: float = DEFAULT_TIMEOUT_SECONDS,
    dpi: int = DEFAULT_DPI,
) -> Dict[str, Any]:
    """Render a raster page, query nine sequential Ollama crops, and map results to PDF points."""
    if dpi <= 0:
        raise ValueError("dpi must be positive")
    pixmap = page.get_pixmap(dpi=dpi, alpha=False)
    page_width = page.rect.width
    page_height = page.rect.height
    page_number = page.number + 1
    scale_x = page_width / pixmap.width
    scale_y = page_height / pixmap.height
    results: List[Dict[str, Any]] = []
    failures: List[str] = []
    page_ocr_boxes = []
    page_ocr_pixmap = page.get_pixmap(dpi=120, alpha=False)
    for text, bbox in _local_text_boxes(page_ocr_pixmap.tobytes("png")):
        page_ocr_boxes.append(
            (
                text,
                [
                    bbox[0] * page_width / page_ocr_pixmap.width,
                    bbox[1] * page_height / page_ocr_pixmap.height,
                    bbox[2] * page_width / page_ocr_pixmap.width,
                    bbox[3] * page_height / page_ocr_pixmap.height,
                ],
            )
        )
    try:
        from .pdf_extractor import parse_dimension_string
    except ImportError:
        from pdf_extractor import parse_dimension_string

    for region in _grid_regions(pixmap.width, pixmap.height):
        x0, y0, x1, y1 = region
        crop_rect = fitz.Rect(
            x0 * scale_x,
            y0 * scale_y,
            x1 * scale_x,
            y1 * scale_y,
        )
        source_crop_width = x1 - x0
        source_crop_height = y1 - y0
        scale = min(
            1.0,
            MAX_CROP_PIXELS / max(source_crop_width, source_crop_height, 1),
        )
        crop_width = max(1, round(source_crop_width * scale))
        crop_height = max(1, round(source_crop_height * scale))
        crop_dpi = max(36, round(dpi * scale))
        crop = page.get_pixmap(clip=crop_rect, dpi=crop_dpi, alpha=False)
        crop_width, crop_height = crop.width, crop.height
        crop_scale_x = (crop_rect.x1 - crop_rect.x0) / crop_width
        crop_scale_y = (crop_rect.y1 - crop_rect.y0) / crop_height
        crop_bytes = crop.tobytes("png")
        try:
            crop_results = _parse_response(
                _call_ollama(crop_bytes, timeout_seconds)
            )
        except LocalAIExtractionError as exc:
            failures.append(str(exc))
            crop_results = []

        estimated_count = sum(1 for item in crop_results if item.get("estimated_bbox"))
        estimated_index = 0
        local_boxes = []
        if estimated_count:
            for ocr_text, pdf_box in page_ocr_boxes:
                center_x = (pdf_box[0] + pdf_box[2]) / 2
                center_y = (pdf_box[1] + pdf_box[3]) / 2
                if (
                    crop_rect.x0 <= center_x <= crop_rect.x1
                    and crop_rect.y0 <= center_y <= crop_rect.y1
                ):
                    local_boxes.append(
                        (
                            ocr_text,
                            [
                                (pdf_box[0] - crop_rect.x0) / crop_scale_x,
                                (pdf_box[1] - crop_rect.y0) / crop_scale_y,
                                (pdf_box[2] - crop_rect.x0) / crop_scale_x,
                                (pdf_box[3] - crop_rect.y0) / crop_scale_y,
                            ],
                        )
                    )
        for item in crop_results:
            if item["confidence"] < OCR_MIN_CONFIDENCE:
                continue
            cx0, cy0, cx1, cy1 = item["bbox"]
            if item.get("estimated_bbox"):
                matched_box = next(
                    (
                        box
                        for ocr_text, box in local_boxes
                        if _box_matches_text(item["text"], ocr_text)
                    ),
                    None,
                )
                if matched_box:
                    cx0, cy0, cx1, cy1 = matched_box
                    item["estimated_bbox"] = False
                else:
                    columns = max(1, math.ceil(math.sqrt(estimated_count)))
                    rows = max(1, math.ceil(estimated_count / columns))
                    column = estimated_index % columns
                    row = estimated_index // columns
                    cx = crop_width * (column + 0.5) / columns
                    cy = crop_height * (row + 0.5) / rows
                    half_width = max(12.0, crop_width / columns * 0.18)
                    half_height = max(8.0, crop_height / rows * 0.18)
                    cx0, cy0 = cx - half_width, cy - half_height
                    cx1, cy1 = cx + half_width, cy + half_height
                estimated_index += 1
            cx0 = max(0.0, min(float(crop_width), cx0))
            cy0 = max(0.0, min(float(crop_height), cy0))
            cx1 = max(0.0, min(float(crop_width), cx1))
            cy1 = max(0.0, min(float(crop_height), cy1))
            pdf_bbox = [
                crop_rect.x0 + cx0 * crop_scale_x,
                crop_rect.y0 + cy0 * crop_scale_y,
                crop_rect.x0 + cx1 * crop_scale_x,
                crop_rect.y0 + cy1 * crop_scale_y,
            ]
            parsed_model = parse_dimension_string(item["text"])
            results.append(
                {
                    "dimensionText": item["text"],
                    "type": item["type"],
                    "bbox": pdf_bbox,
                    "confidence": item["confidence"],
                    "nominalValue": (
                        parsed_model.get("nominalValue")
                        if parsed_model and parsed_model.get("found")
                        else None
                    ),
                }
            )
    if failures and not results:
        raise LocalAIExtractionError(failures[0])

    unique: List[Dict[str, Any]] = []
    for item in results:
        if not any(_is_duplicate(item, existing) for existing in unique):
            unique.append(item)

    items = []
    for item in unique:
        x0, y0, x1, y1 = item["bbox"]
        dimension_type = item["type"].upper()
        items.append(
            {
                "normX": round(((x0 + x1) / 2) / page_width, 4),
                "normY": round(((y0 + y1) / 2) / page_height, 4),
                "bbox": {
                    "x0": round(x0 / page_width, 4),
                    "y0": round(y0 / page_height, 4),
                    "x1": round(x1 / page_width, 4),
                    "y1": round(y1 / page_height, 4),
                },
                "dimensionText": item["dimensionText"],
                "rawText": item["dimensionText"],
                "dimensionType": dimension_type,
                "type": item["type"],
                "pageNumber": page_number,
                "confidence": round(min(1.0, item.get("confidence", 0.75)), 3),
                "positionEstimated": bool(item.get("estimated_bbox")),
                "extractionMode": "GLM_OCR_AUTOMATIC",
            }
        )
    return {
        "items": items,
        "cropCount": GRID_SIZE * GRID_SIZE,
        "errors": failures,
        "model": MODEL_NAME,
        "overlap": GRID_OVERLAP_RATIO,
        "ocrProvider": "ollama",
    }
