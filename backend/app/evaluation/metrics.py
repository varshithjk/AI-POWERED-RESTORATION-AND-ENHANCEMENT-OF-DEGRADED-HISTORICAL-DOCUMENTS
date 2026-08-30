"""
Real quality evaluation metrics for restored documents.
Uses OpenCV for PSNR/SSIM and scikit-learn for classification metrics.

IMPORTANT: Metrics are ONLY computed when ground truth is available.
Never fabricated.
"""
import cv2
import numpy as np
from typing import Optional, Dict, Any
from sklearn.metrics import accuracy_score, precision_score, recall_score, f1_score
import math


def compute_psnr(restored: np.ndarray, ground_truth: np.ndarray) -> float:
    """
    Compute Peak Signal-to-Noise Ratio (PSNR) using OpenCV.
    Higher PSNR = better restoration quality.
    """
    if restored.shape != ground_truth.shape:
        ground_truth = cv2.resize(
            ground_truth,
            (restored.shape[1], restored.shape[0]),
            interpolation=cv2.INTER_AREA,
        )
    mse = float(np.mean((restored.astype(np.float64) - ground_truth.astype(np.float64)) ** 2))
    if mse == 0:
        return 100.0
    return float(20 * math.log10(255.0 / math.sqrt(mse)))


def compute_ssim(restored: np.ndarray, ground_truth: np.ndarray) -> float:
    """
    Compute Structural Similarity Index (SSIM) using OpenCV quality module.
    Falls back to manual SSIM computation if quality module unavailable.
    """
    if restored.shape != ground_truth.shape:
        ground_truth = cv2.resize(
            ground_truth,
            (restored.shape[1], restored.shape[0]),
            interpolation=cv2.INTER_AREA,
        )

    try:
        # Try OpenCV quality module (available in opencv-contrib)
        ssim_obj = cv2.quality.QualitySSIM_create(ground_truth)
        result = ssim_obj.compute(restored)
        return float(result[0])
    except AttributeError:
        # Fallback: manual SSIM calculation
        return _manual_ssim(restored, ground_truth)


def _manual_ssim(img1: np.ndarray, img2: np.ndarray) -> float:
    """Manual SSIM implementation as fallback."""
    C1 = (0.01 * 255) ** 2
    C2 = (0.03 * 255) ** 2

    img1 = img1.astype(np.float64)
    img2 = img2.astype(np.float64)

    kernel = cv2.getGaussianKernel(11, 1.5)
    window = np.outer(kernel, kernel.transpose())

    mu1 = cv2.filter2D(img1, -1, window)[5:-5, 5:-5]
    mu2 = cv2.filter2D(img2, -1, window)[5:-5, 5:-5]

    mu1_sq = mu1 ** 2
    mu2_sq = mu2 ** 2
    mu1_mu2 = mu1 * mu2

    sigma1_sq = cv2.filter2D(img1 ** 2, -1, window)[5:-5, 5:-5] - mu1_sq
    sigma2_sq = cv2.filter2D(img2 ** 2, -1, window)[5:-5, 5:-5] - mu2_sq
    sigma12 = cv2.filter2D(img1 * img2, -1, window)[5:-5, 5:-5] - mu1_mu2

    ssim_map = ((2 * mu1_mu2 + C1) * (2 * sigma12 + C2)) / (
        (mu1_sq + mu2_sq + C1) * (sigma1_sq + sigma2_sq + C2)
    )
    return float(ssim_map.mean())


def compute_binarization_metrics(
    restored: np.ndarray,
    ground_truth: np.ndarray,
) -> Dict[str, float]:
    """
    Compute pixel-level classification metrics by binarizing both images
    with Otsu thresholding and comparing text vs background predictions.
    """
    if restored.shape != ground_truth.shape:
        ground_truth = cv2.resize(
            ground_truth,
            (restored.shape[1], restored.shape[0]),
            interpolation=cv2.INTER_AREA,
        )

    _, bin_restored = cv2.threshold(
        restored, 0, 1, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU
    )
    _, bin_gt = cv2.threshold(
        ground_truth, 0, 1, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU
    )

    y_pred = bin_restored.flatten()
    y_true = bin_gt.flatten()

    return {
        "accuracy": float(accuracy_score(y_true, y_pred)),
        "precision": float(precision_score(y_true, y_pred, zero_division=0)),
        "recall": float(recall_score(y_true, y_pred, zero_division=0)),
        "f1Score": float(f1_score(y_true, y_pred, zero_division=0)),
    }


def evaluate_restoration(
    restored_path: str,
    ground_truth_path: Optional[str],
    model_name: str,
) -> Dict[str, Any]:
    """
    Evaluate restoration quality against ground truth.

    If no ground truth: returns groundTruthAvailable=False with null metrics.
    NEVER fabricates metrics.
    """
    if not ground_truth_path:
        return {
            "groundTruthAvailable": False,
            "accuracy": None,
            "precision": None,
            "recall": None,
            "f1Score": None,
            "psnr": None,
            "ssim": None,
        }

    restored = cv2.imread(restored_path, cv2.IMREAD_GRAYSCALE)
    gt = cv2.imread(ground_truth_path, cv2.IMREAD_GRAYSCALE)

    if restored is None or gt is None:
        return {
            "groundTruthAvailable": False,
            "accuracy": None,
            "precision": None,
            "recall": None,
            "f1Score": None,
            "psnr": None,
            "ssim": None,
        }

    psnr = compute_psnr(restored, gt)
    ssim = compute_ssim(restored, gt)
    bin_metrics = compute_binarization_metrics(restored, gt)

    return {
        "groundTruthAvailable": True,
        "accuracy": round(bin_metrics["accuracy"], 6),
        "precision": round(bin_metrics["precision"], 6),
        "recall": round(bin_metrics["recall"], 6),
        "f1Score": round(bin_metrics["f1Score"], 6),
        "psnr": round(psnr, 4),
        "ssim": round(ssim, 6),
    }
