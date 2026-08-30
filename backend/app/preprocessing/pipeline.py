"""
Real image preprocessing pipeline for historical document restoration.

Pipeline stages:
1. Image validation (dimensions, channels, integrity)
2. Grayscale conversion (OpenCV)
3. Noise reduction (Gaussian, Median, or Bilateral filtering)
4. Background correction (morphological surface estimation)
5. CLAHE contrast enhancement
6. Normalization to [0, 1] float32
7. Tensor conversion for PyTorch

All operations are real OpenCV/NumPy computations.
No fake or placeholder preprocessing.
"""
import cv2
import numpy as np
import torch
from pathlib import Path
from typing import Optional, Tuple, Dict, Any
from dataclasses import dataclass


@dataclass
class PreprocessingResult:
    """Contains all artifacts from the preprocessing pipeline."""
    grayscale: np.ndarray             # uint8 grayscale [0, 255]
    preprocessed: np.ndarray          # uint8 after all processing [0, 255]
    tensor: torch.Tensor              # float32 normalized [0, 1] ready for model
    original_size: Tuple[int, int]    # (H, W)
    config: Dict[str, Any]


def validate_image(image_path: str) -> Tuple[np.ndarray, Dict[str, Any]]:
    """
    Load and validate an image. Raises ValueError for invalid images.

    Returns:
        (image_array, metadata_dict)
    """
    img = cv2.imread(image_path, cv2.IMREAD_UNCHANGED)
    if img is None:
        raise ValueError(f"Cannot read image from path: {image_path}")

    # Handle TIFF multi-page (take first page)
    if img.ndim == 4:
        img = img[:, :, :, 0]

    h, w = img.shape[:2]
    channels = 1 if img.ndim == 2 else img.shape[2]

    if h < 32 or w < 32:
        raise ValueError(f"Image too small: {w}x{h}. Minimum 32x32 required.")
    if h > 20000 or w > 20000:
        raise ValueError(f"Image too large: {w}x{h}. Maximum 20000x20000 supported.")

    metadata = {
        "width": w,
        "height": h,
        "channels": channels,
        "dtype": str(img.dtype),
    }
    return img, metadata


def convert_to_grayscale(image: np.ndarray) -> np.ndarray:
    """
    Convert image to grayscale using OpenCV luminosity method.
    Handles multi-channel images properly. Returns uint8 array.
    """
    if image.ndim == 2:
        # Already grayscale
        gray = image
    elif image.shape[2] == 4:
        # RGBA: drop alpha channel first
        bgr = image[:, :, :3]
        gray = cv2.cvtColor(bgr, cv2.COLOR_BGR2GRAY)
    elif image.shape[2] == 3:
        gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    else:
        gray = image[:, :, 0]

    # Normalize to uint8 if needed (e.g., 16-bit TIFF)
    if gray.dtype != np.uint8:
        gray = cv2.normalize(gray, None, 0, 255, cv2.NORM_MINMAX).astype(np.uint8)

    return gray


def reduce_noise(
    gray: np.ndarray,
    method: str = "median",
    strength: int = 3,
) -> np.ndarray:
    """
    Apply noise reduction to the grayscale image.

    Methods:
    - 'gaussian': Gaussian blur (preserves edges less well)
    - 'median': Median filter (good for salt-and-pepper noise, preserves edges)
    - 'bilateral': Bilateral filter (edge-preserving, slower)

    strength: kernel size for gaussian/median, or sigma for bilateral
    """
    if method == "gaussian":
        ksize = max(3, strength | 1)  # ensure odd
        return cv2.GaussianBlur(gray, (ksize, ksize), 0)
    elif method == "median":
        ksize = max(3, strength | 1)
        return cv2.medianBlur(gray, ksize)
    elif method == "bilateral":
        d = min(9, max(5, strength))
        sigma = 75
        return cv2.bilateralFilter(gray, d, sigma, sigma)
    else:
        raise ValueError(f"Unknown noise reduction method: {method}")


def correct_background(gray: np.ndarray, kernel_size: int = 51) -> np.ndarray:
    """
    Correct uneven illumination and aged paper discoloration using
    morphological background estimation (top-hat/bottom-hat transform).

    This estimates the background by morphological closing (removing text)
    and then normalizes the foreground against it. Effective for:
    - Uneven lighting from aged document scanning
    - Large-scale intensity gradients across the page
    - Yellowed/browning paper background

    Args:
        gray: uint8 grayscale image
        kernel_size: structuring element size (larger = smoother background estimate)

    Returns:
        Background-corrected uint8 image
    """
    # Create large structuring element to estimate background
    kernel = cv2.getStructuringElement(
        cv2.MORPH_RECT,
        (kernel_size, kernel_size),
    )

    # Morphological closing estimates background (text is dark, removed by dilation)
    background = cv2.morphologyEx(gray, cv2.MORPH_CLOSE, kernel)

    # Divide: normalize each pixel by its estimated background
    # This flattens uneven illumination
    normalized = np.divide(
        gray.astype(np.float32),
        background.astype(np.float32) + 1e-6,
        dtype=np.float32,
    )

    # Rescale to [0, 255]
    corrected = cv2.normalize(normalized, None, 0, 255, cv2.NORM_MINMAX).astype(np.uint8)
    return corrected


def enhance_contrast_clahe(
    gray: np.ndarray,
    clip_limit: float = 2.0,
    tile_grid_size: int = 8,
) -> np.ndarray:
    """
    Apply Contrast Limited Adaptive Histogram Equalization (CLAHE).

    CLAHE divides the image into tiles and applies histogram equalization
    to each tile, limiting contrast amplification to reduce noise amplification.
    This increases text/background separation without over-darkening the image.

    Args:
        gray: uint8 grayscale image
        clip_limit: Maximum slope of CDF (higher = more contrast, more noise)
        tile_grid_size: Number of tiles per axis

    Returns:
        CLAHE-enhanced uint8 image
    """
    clahe = cv2.createCLAHE(
        clipLimit=clip_limit,
        tileGridSize=(tile_grid_size, tile_grid_size),
    )
    return clahe.apply(gray)


def normalize_for_inference(image: np.ndarray) -> np.ndarray:
    """
    Normalize pixel values to [0, 1] float32 for neural network input.
    Normalization is applied exactly once.
    """
    return image.astype(np.float32) / 255.0


def to_tensor(normalized: np.ndarray) -> torch.Tensor:
    """
    Convert normalized numpy array (H, W) to PyTorch tensor (1, 1, H, W).
    """
    tensor = torch.from_numpy(normalized).float()
    if tensor.ndim == 2:
        tensor = tensor.unsqueeze(0).unsqueeze(0)  # (H, W) → (1, 1, H, W)
    elif tensor.ndim == 3:
        tensor = tensor.permute(2, 0, 1).unsqueeze(0)  # (H, W, C) → (1, C, H, W)
    return tensor


def preprocess_document(
    image_path: str,
    grayscale: bool = True,
    noise_reduction: bool = True,
    noise_method: str = "median",
    noise_strength: int = 3,
    background_correction: bool = True,
    contrast_enhancement: bool = True,
    clahe_clip_limit: float = 2.0,
    clahe_tile_grid_size: int = 8,
    normalization: bool = True,
) -> PreprocessingResult:
    """
    Full preprocessing pipeline for a historical document image.

    Args:
        image_path: Path to the original image
        grayscale: Convert to grayscale
        noise_reduction: Apply noise filtering
        noise_method: 'gaussian', 'median', or 'bilateral'
        noise_strength: Kernel size or filter strength
        background_correction: Apply morphological illumination correction
        contrast_enhancement: Apply CLAHE contrast enhancement
        clahe_clip_limit: CLAHE clip limit
        clahe_tile_grid_size: CLAHE tile grid size
        normalization: Normalize to [0, 1]

    Returns:
        PreprocessingResult with grayscale, preprocessed, tensor, size, config
    """
    config = {
        "grayscale": grayscale,
        "noiseReduction": noise_reduction,
        "noiseMethod": noise_method,
        "noiseStrength": noise_strength,
        "backgroundCorrection": background_correction,
        "contrastEnhancement": contrast_enhancement,
        "claheClipLimit": clahe_clip_limit,
        "claheTileGridSize": clahe_tile_grid_size,
        "normalization": normalization,
    }

    # Step 1: Load and validate
    original_img, metadata = validate_image(image_path)
    original_size = (metadata["height"], metadata["width"])

    # Step 2: Convert to grayscale
    gray = convert_to_grayscale(original_img)

    # Start processing pipeline
    processed = gray.copy()

    # Step 3: Noise reduction
    if noise_reduction:
        processed = reduce_noise(processed, method=noise_method, strength=noise_strength)

    # Step 4: Background correction (illumination normalization)
    if background_correction:
        kernel_size = min(101, max(21, min(original_size) // 10 | 1))  # adaptive size
        processed = correct_background(processed, kernel_size=kernel_size)

    # Step 5: CLAHE contrast enhancement
    if contrast_enhancement:
        processed = enhance_contrast_clahe(
            processed,
            clip_limit=clahe_clip_limit,
            tile_grid_size=clahe_tile_grid_size,
        )

    # Step 6: Normalization and tensor conversion
    if normalization:
        normalized = normalize_for_inference(processed)
        tensor = to_tensor(normalized)
    else:
        normalized = processed.astype(np.float32) / 255.0
        tensor = to_tensor(normalized)

    return PreprocessingResult(
        grayscale=gray,
        preprocessed=processed,
        tensor=tensor,
        original_size=original_size,
        config=config,
    )
