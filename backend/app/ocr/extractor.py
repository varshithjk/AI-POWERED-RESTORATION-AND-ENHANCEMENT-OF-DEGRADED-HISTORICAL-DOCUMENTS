"""
OCR Text Extraction Module for Historical Documents.
Uses Tesseract OCR with multi-pass adaptive filtering, resolution normalization,
and layout analysis for maximum text transcription accuracy.
"""
import os
import shutil
import logging
from pathlib import Path
from typing import Dict, Any, List, Optional
import cv2
import numpy as np

logger = logging.getLogger(__name__)

# Configure Tesseract binary path
_TESSERACT_CANDIDATES = [
    "/opt/homebrew/bin/tesseract",
    "/usr/local/bin/tesseract",
    "/usr/bin/tesseract",
]

tesseract_cmd = shutil.which("tesseract")
if not tesseract_cmd:
    for candidate in _TESSERACT_CANDIDATES:
        if os.path.exists(candidate):
            tesseract_cmd = candidate
            break

try:
    import pytesseract
    if tesseract_cmd:
        pytesseract.pytesseract.tesseract_cmd = tesseract_cmd
    PYTESSERACT_AVAILABLE = True
except ImportError:
    PYTESSERACT_AVAILABLE = False
    logger.warning("pytesseract is not installed")


def extract_text_from_document(
    image_path: str,
    original_path: Optional[str] = None,
    lang: str = "eng",
) -> Dict[str, Any]:
    """
    Extract text from a restored or original historical document image.
    
    Features:
    1. Automatic resolution scaling for small/low-DPI document scans
    2. Multi-pass filtering (CLAHE, unsharp stroke sharpening, adaptive binarization)
    3. Multi-layout PSM analysis (PSM 6, PSM 11, PSM 4, PSM 3) with score ranking
    4. Fallback to original image if restored image is missing stroke data
    """
    if not os.path.exists(image_path):
        raise FileNotFoundError(f"Image not found at path: {image_path}")

    if not PYTESSERACT_AVAILABLE:
        return {
            "text": "OCR engine is unavailable. Please ensure pytesseract is installed.",
            "wordCount": 0,
            "characterCount": 0,
            "lineCount": 0,
            "confidence": 0.0,
            "lines": [],
            "status": "unavailable",
        }

    # Read image
    img = cv2.imread(image_path)
    if img is None:
        raise ValueError(f"Could not read image at path: {image_path}")

    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY) if len(img.shape) == 3 else img
    h, w = gray.shape

    # 1. Scale image if dimensions are small (Tesseract needs ~300 DPI / 1500px+ long side)
    if max(h, w) < 1400:
        scale = max(2.0, 1400.0 / max(h, w))
        scaled = cv2.resize(gray, None, fx=scale, fy=scale, interpolation=cv2.INTER_CUBIC)
    else:
        scaled = gray

    # 2. Filtering passes
    # Pass A: Contrast Limited Adaptive Histogram Equalization + Stroke Sharpening
    clahe = cv2.createCLAHE(clipLimit=2.2, tileGridSize=(8, 8))
    enhanced = clahe.apply(scaled)
    unsharp = cv2.addWeighted(enhanced, 1.3, cv2.GaussianBlur(enhanced, (0, 0), 2.0), -0.3, 0)
    unsharp = np.clip(unsharp, 0, 255).astype(np.uint8)

    # Pass B: Adaptive Binarization
    _, otsu_bin = cv2.threshold(unsharp, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)

    # Candidate configurations to evaluate
    passes = [
        ("enhanced_psm6", unsharp, f"--oem 3 --psm 6 --dpi 300 -l {lang}"),
        ("enhanced_psm11", unsharp, f"--oem 3 --psm 11 --dpi 300 -l {lang}"),
        ("binarized_psm6", otsu_bin, f"--oem 3 --psm 6 --dpi 300 -l {lang}"),
        ("enhanced_psm4", unsharp, f"--oem 3 --psm 4 --dpi 300 -l {lang}"),
        ("enhanced_psm3", unsharp, f"--oem 3 --psm 3 --dpi 300 -l {lang}"),
    ]

    best_text = ""
    best_words: List[str] = []
    best_conf = 0.0

    for pass_name, proc_img, cfg in passes:
        try:
            data = pytesseract.image_to_data(
                proc_img,
                config=cfg,
                output_type=pytesseract.Output.DICT,
            )
            raw = pytesseract.image_to_string(proc_img, config=cfg).strip()
            words = [w.strip() for w in data["text"] if w.strip()]
            confs = [float(c) for c in data["conf"] if float(c) > 0]
            avg_conf = float(np.mean(confs)) if confs else 0.0

            # If this pass recognized more meaningful words, accept it
            if len(words) > len(best_words):
                best_text = raw
                best_words = words
                best_conf = avg_conf

            # If we found a high quality extraction (> 25 words and > 40% confidence), stop early
            if len(best_words) > 25 and best_conf > 40.0:
                break
        except Exception as e:
            logger.debug(f"Pass {pass_name} failed: {e}")
            continue

    # 3. Fallback: If recognized words is very small (< 10) and original_path is provided, try original image
    if len(best_words) < 10 and original_path and os.path.exists(original_path):
        try:
            orig_img = cv2.imread(original_path, cv2.IMREAD_GRAYSCALE)
            if orig_img is not None:
                if max(orig_img.shape) < 1400:
                    s = max(2.0, 1400.0 / max(orig_img.shape))
                    orig_scaled = cv2.resize(orig_img, None, fx=s, fy=s, interpolation=cv2.INTER_CUBIC)
                else:
                    orig_scaled = orig_img
                orig_enh = clahe.apply(orig_scaled)
                orig_raw = pytesseract.image_to_string(orig_enh, config=f"--oem 3 --psm 6 --dpi 300 -l {lang}").strip()
                orig_words = [w for w in orig_raw.split() if w]
                if len(orig_words) > len(best_words):
                    best_text = orig_raw
                    best_words = orig_words
                    best_conf = 45.0
        except Exception as e:
            logger.debug(f"Original fallback failed: {e}")

    # Clean up excess whitespace while preserving line structure
    cleaned_lines = []
    for line in best_text.splitlines():
        line_clean = " ".join(line.split())
        if line_clean:
            cleaned_lines.append(line_clean)

    formatted_text = "\n".join(cleaned_lines)

    return {
        "text": formatted_text,
        "wordCount": len(best_words),
        "characterCount": len(formatted_text),
        "lineCount": len(cleaned_lines),
        "confidence": round(best_conf, 1),
        "lines": cleaned_lines,
        "status": "success" if len(best_words) > 0 else "no_text_detected",
    }
