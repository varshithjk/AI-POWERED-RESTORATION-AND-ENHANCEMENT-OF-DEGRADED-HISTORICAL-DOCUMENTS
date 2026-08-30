"""
High-Clarity Image & Text Restoration Post-Processing.

Features:
1. Native resolution preservation with edge-aware sharpening
2. Background stain suppression and illumination leveling
3. Deep ink contrast optimization for high readability
4. High-definition binarization for OCR & transcription
"""
import cv2
import numpy as np
import logging

logger = logging.getLogger(__name__)


def enhance_restoration_clarity(
    image: np.ndarray,
    sharpness_strength: float = 1.2,
    contrast_boost: float = 1.15,
    denoise: bool = True,
    preserve_dimensions: bool = True,
    target_min_dim: int = 1200,
) -> np.ndarray:
    """
    Enhance the clarity, sharpness, and readability of restored document text.
    Maintains native dimensions and runs fast vectorized OpenCV/NumPy transformations.
    """
    if image is None or image.size == 0:
        return image

    is_color = len(image.shape) == 3 and image.shape[2] >= 3
    h, w = image.shape[:2]

    # Handle scaling only if explicitly requested and preserve_dimensions is False
    if not preserve_dimensions and max(h, w) < target_min_dim:
        scale = max(2.0, float(target_min_dim) / max(h, w))
        resized = cv2.resize(image, None, fx=scale, fy=scale, interpolation=cv2.INTER_LANCZOS4)
    else:
        resized = image

    if is_color:
        gray = cv2.cvtColor(resized, cv2.COLOR_BGR2GRAY if resized.shape[2] == 3 else cv2.COLOR_BGRA2GRAY)
    else:
        gray = resized.copy()

    # 1. Edge-preserving smoothing to eliminate high-frequency noise
    if denoise:
        denoised = cv2.bilateralFilter(gray, d=5, sigmaColor=30, sigmaSpace=30)
    else:
        denoised = gray

    # 2. Fast Unsharp Masking for character stroke sharpness
    gaussian = cv2.GaussianBlur(denoised, (0, 0), sigmaX=1.5)
    unsharp = cv2.addWeighted(denoised, 1.0 + sharpness_strength, gaussian, -sharpness_strength, 0)
    unsharp = np.clip(unsharp, 0, 255).astype(np.uint8)

    # 3. Adaptive CLAHE for high localized contrast between ink and parchment
    clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
    clahe_enhanced = clahe.apply(unsharp)

    # 4. Background illumination leveling & stain whitening
    kernel_size = max(15, min(clahe_enhanced.shape[:2]) // 25)
    if kernel_size % 2 == 0:
        kernel_size += 1
    bg_kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (kernel_size, kernel_size))
    background = cv2.morphologyEx(clahe_enhanced, cv2.MORPH_CLOSE, bg_kernel)

    normalized_bg = np.divide(
        clahe_enhanced.astype(np.float32),
        np.maximum(background.astype(np.float32), 1.0)
    ) * 255.0
    normalized_bg = np.clip(normalized_bg, 0, 255).astype(np.uint8)

    # 5. Fast percentile contrast stretching
    p_low, p_high = np.percentile(normalized_bg, (3, 97))
    if p_high > p_low:
        stretched = np.clip((normalized_bg.astype(np.float32) - p_low) * (255.0 / (p_high - p_low)), 0, 255)
    else:
        stretched = normalized_bg.astype(np.float32)

    # 6. Deepen faint ink strokes with smooth gamma adjustment
    gamma = 1.0 / max(0.5, contrast_boost)
    normalized = stretched / 255.0
    gamma_corrected = np.power(normalized, gamma) * 255.0
    final_gray = np.clip(gamma_corrected, 0, 255).astype(np.uint8)

    if is_color:
        final = cv2.cvtColor(final_gray, cv2.COLOR_GRAY2BGR)
        return final
    return final_gray


def binarize_clarity_text(image: np.ndarray) -> np.ndarray:
    """
    Produce a clean, high-contrast binarized document (pure black ink on white background).
    """
    if len(image.shape) == 3:
        gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    else:
        gray = image.copy()

    # Smooth slightly to eliminate high-frequency noise
    smoothed = cv2.GaussianBlur(gray, (3, 3), 0)

    # Otsu + Adaptive Gaussian hybrid
    otsu_thresh, _ = cv2.threshold(smoothed, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    adaptive = cv2.adaptiveThreshold(
        smoothed, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, cv2.THRESH_BINARY, 25, 10
    )

    combined = cv2.bitwise_and(adaptive, cv2.threshold(smoothed, otsu_thresh, 255, cv2.THRESH_BINARY)[1])
    return combined


def prepare_image_for_ocr(image_path: str) -> np.ndarray:
    """
    Prepares a restored historical image for optimal OCR accuracy.
    """
    img = cv2.imread(image_path, cv2.IMREAD_GRAYSCALE)
    if img is None:
        raise FileNotFoundError(f"Image not found at path: {image_path}")

    enhanced = enhance_restoration_clarity(img, sharpness_strength=1.4, contrast_boost=1.2, preserve_dimensions=True)
    return enhanced
