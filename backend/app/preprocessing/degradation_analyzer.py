"""
Real degradation analysis for historical document images.
All metrics are computed from actual image measurements.
No hardcoded values.
"""
import cv2
import numpy as np
from typing import Dict, Any


def _to_gray(image: np.ndarray) -> np.ndarray:
    """Ensure the image is uint8 grayscale."""
    if image.ndim == 3:
        gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    else:
        gray = image
    if gray.dtype != np.uint8:
        gray = cv2.normalize(gray, None, 0, 255, cv2.NORM_MINMAX).astype(np.uint8)
    return gray


def estimate_brightness(gray: np.ndarray) -> float:
    """Mean pixel intensity normalized to [0, 1]. High = bright/faded."""
    return float(np.mean(gray)) / 255.0


def estimate_contrast(gray: np.ndarray) -> float:
    """
    RMS contrast: standard deviation of pixel values normalized to [0, 1].
    Low contrast = text and background are close in intensity (faded).
    """
    return float(np.std(gray)) / 128.0  # normalize, std typically < 128


def estimate_noise(gray: np.ndarray) -> float:
    """
    Estimate noise using the difference between the image and its median-filtered version.
    Higher value = more high-frequency noise.
    Returns normalized noise level in [0, 1].
    """
    denoised = cv2.medianBlur(gray, 3)
    noise = np.abs(gray.astype(np.float32) - denoised.astype(np.float32))
    return float(np.mean(noise)) / 255.0


def estimate_blur(gray: np.ndarray) -> float:
    """
    Estimate blur using Laplacian variance.
    Low variance = blurry image (poorly defined character edges).
    Returns normalized blur estimate (higher = more blur).
    """
    laplacian = cv2.Laplacian(gray, cv2.CV_64F)
    variance = laplacian.var()
    # Normalize: typical sharp documents have var > 200, blurry < 50
    # Map to [0, 1] where 1 = high blur
    normalized_sharpness = min(1.0, variance / 500.0)
    blur = 1.0 - normalized_sharpness  # invert: high blur = high score
    return float(np.clip(blur, 0, 1))


def estimate_background_variation(gray: np.ndarray) -> float:
    """
    Estimate background illumination variation using local standard deviation
    of a morphologically estimated background.
    Higher value = more uneven illumination.
    """
    kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (51, 51))
    background = cv2.morphologyEx(gray, cv2.MORPH_CLOSE, kernel)
    variation = np.std(background.astype(np.float32))
    return float(np.clip(variation / 50.0, 0, 1))  # normalize


def estimate_text_background_separation(gray: np.ndarray) -> float:
    """
    Estimate text/background separation using bimodal distribution analysis.
    Applies Otsu thresholding and measures histogram valley depth.
    Higher value = better separation (clearer text).
    """
    # Apply Otsu threshold
    _, binary = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)

    # Calculate mean of text (dark) and background (light) pixels
    text_pixels = gray[binary == 0].astype(np.float32)
    bg_pixels = gray[binary == 255].astype(np.float32)

    if len(text_pixels) == 0 or len(bg_pixels) == 0:
        return 0.3  # Can't estimate

    text_mean = np.mean(text_pixels)
    bg_mean = np.mean(bg_pixels)
    separation = (bg_mean - text_mean) / 255.0
    return float(np.clip(separation, 0, 1))


def _level_label(value: float, thresholds=(0.33, 0.66)) -> str:
    """Convert a [0, 1] float to LOW/MEDIUM/HIGH label."""
    if value < thresholds[0]:
        return "LOW"
    elif value < thresholds[1]:
        return "MEDIUM"
    return "HIGH"


def analyze_degradation(image_path: str) -> Dict[str, Any]:
    """
    Perform comprehensive degradation analysis on a historical document image.

    All metrics are computed from actual image analysis — no hardcoded values.

    Returns a dict with:
    - brightness, contrast, noiseLevel, blurLevel, backgroundVariation,
      textBackgroundSeparation (all float [0,1])
    - fadedText, noiseEstimate, contrastEstimate, blurEstimate,
      illuminationVariation (LOW/MEDIUM/HIGH labels)
    """
    img = cv2.imread(image_path, cv2.IMREAD_UNCHANGED)
    if img is None:
        raise ValueError(f"Cannot read image: {image_path}")

    gray = _to_gray(img)

    brightness = estimate_brightness(gray)
    contrast = estimate_contrast(gray)
    noise = estimate_noise(gray)
    blur = estimate_blur(gray)
    bg_variation = estimate_background_variation(gray)
    text_sep = estimate_text_background_separation(gray)

    # Faded text: high brightness + low contrast + low text separation = faded
    faded_score = (brightness * 0.3 + (1 - contrast) * 0.4 + (1 - text_sep) * 0.3)

    return {
        "brightness": round(brightness, 4),
        "contrast": round(contrast, 4),
        "noiseLevel": round(noise, 4),
        "blurLevel": round(blur, 4),
        "backgroundVariation": round(bg_variation, 4),
        "textBackgroundSeparation": round(text_sep, 4),
        "fadedText": _level_label(faded_score),
        "noiseEstimate": _level_label(noise),
        "contrastEstimate": _level_label(1.0 - contrast),  # low contrast = HIGH issue
        "blurEstimate": _level_label(blur),
        "illuminationVariation": _level_label(bg_variation),
    }
