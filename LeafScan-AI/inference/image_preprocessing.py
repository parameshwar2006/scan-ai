"""OpenCV leaf image preprocessing and quality/non-leaf rejection."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Tuple

import cv2
import numpy as np


@dataclass
class ImageQualityResult:
    is_valid_leaf: bool
    is_blurry: bool
    is_poor_lighting: bool
    blur_score: float
    brightness: float
    leaf_area_ratio: float
    reason: str


def check_leaf_quality(
    img_bgr: np.ndarray,
    min_blur_var: float = 45.0,
    min_brightness: float = 35.0,
    max_brightness: float = 235.0,
    min_leaf_ratio: float = 0.08,
) -> ImageQualityResult:
    """Assess blur, lighting, and foliage presence to reject non-leaf or low-quality images."""
    gray = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2GRAY)
    blur_score = float(cv2.Laplacian(gray, cv2.CV_64F).var())

    hsv = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2HSV)
    brightness = float(np.mean(hsv[:, :, 2]))

    green_mask = cv2.inRange(hsv, np.array([25, 25, 25]), np.array([95, 255, 255]))
    yellow_brown_mask = cv2.inRange(hsv, np.array([10, 30, 30]), np.array([25, 255, 230]))
    foliage = cv2.bitwise_or(green_mask, yellow_brown_mask)
    kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5))
    foliage = cv2.morphologyEx(foliage, cv2.MORPH_OPEN, kernel)
    leaf_ratio = float(np.count_nonzero(foliage)) / float(img_bgr.shape[0] * img_bgr.shape[1])

    is_blurry = blur_score < min_blur_var
    is_poor_lighting = brightness < min_brightness or brightness > max_brightness
    is_valid_leaf = leaf_ratio >= min_leaf_ratio and not is_blurry and not is_poor_lighting

    if leaf_ratio < min_leaf_ratio:
        reason = "No recognizable plant leaf detected in frame."
    elif is_blurry:
        reason = "Image is too blurry; hold steady and rescan."
    elif brightness < min_brightness:
        reason = "Lighting is too dark; improve lighting."
    elif brightness > max_brightness:
        reason = "Image is overexposed; reduce glare."
    else:
        reason = "Leaf quality verified."

    return ImageQualityResult(
        is_valid_leaf=is_valid_leaf,
        is_blurry=is_blurry,
        is_poor_lighting=is_poor_lighting,
        blur_score=round(blur_score, 2),
        brightness=round(brightness, 2),
        leaf_area_ratio=round(leaf_ratio, 4),
        reason=reason,
    )


def preprocess_for_inference(img_bgr: np.ndarray, size: Tuple[int, int] = (224, 224)) -> Tuple[np.ndarray, np.ndarray]:
    """Convert BGR image to 224x224 RGB float32 batch and uint8 RGB copy."""
    rgb = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2RGB)
    resized = cv2.resize(rgb, size, interpolation=cv2.INTER_LINEAR)
    batch = np.expand_dims(resized.astype(np.float32), axis=0)
    return batch, resized
