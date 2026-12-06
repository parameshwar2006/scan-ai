"""OpenCV image quality assessment and leaf contour segmentation."""

from __future__ import annotations

from typing import List, Tuple

import cv2
import numpy as np

from app.core.config import settings
from app.schemas.prediction import QualityMetrics


def compute_leaf_mask(img_bgr: np.ndarray) -> np.ndarray:
    """Segment likely plant foliage (healthy green + chlorotic yellow/brown spots) in HSV space."""
    hsv = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2HSV)

    # Green foliage range
    green_mask = cv2.inRange(hsv, np.array([25, 25, 25]), np.array([95, 255, 255]))
    # Yellow/amber/brownish diseased leaf tissue range
    diseased_mask = cv2.inRange(hsv, np.array([10, 30, 30]), np.array([25, 255, 230]))

    combined = cv2.bitwise_or(green_mask, diseased_mask)
    kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5))
    combined = cv2.morphologyEx(combined, cv2.MORPH_OPEN, kernel)
    combined = cv2.morphologyEx(combined, cv2.MORPH_CLOSE, kernel)
    return combined


def assess_image_quality(img_bgr: np.ndarray) -> QualityMetrics:
    """Evaluate blur, lighting, and leaf presence in an image."""
    gray = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2GRAY)
    blur_score = float(cv2.Laplacian(gray, cv2.CV_64F).var())

    hsv = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2HSV)
    brightness = float(np.mean(hsv[:, :, 2]))

    leaf_mask = compute_leaf_mask(img_bgr)
    total_pixels = float(img_bgr.shape[0] * img_bgr.shape[1])
    leaf_area_ratio = float(np.count_nonzero(leaf_mask)) / max(total_pixels, 1.0)

    is_blurry = blur_score < settings.MIN_BLUR_LAPLACIAN_VAR
    is_lighting_poor = brightness < settings.MIN_BRIGHTNESS or brightness > settings.MAX_BRIGHTNESS
    is_leaf_detected = leaf_area_ratio >= settings.MIN_LEAF_AREA_RATIO

    if not is_leaf_detected:
        guidance = "No recognizable leaf detected. Position a plant leaf inside the scanning area."
    elif is_blurry:
        guidance = "Image is blurry. Hold steady and request another scan."
    elif brightness < settings.MIN_BRIGHTNESS:
        guidance = "Lighting is too dark. Improve lighting or enable the flashlight."
    elif brightness > settings.MAX_BRIGHTNESS:
        guidance = "Image is overexposed. Reduce glare and try again."
    elif leaf_area_ratio < 0.16:
        guidance = "Move the camera closer so the leaf fills more of the scanning frame."
    else:
        guidance = "Leaf detected. Quality is suitable for analysis."

    return QualityMetrics(
        blur_score=round(blur_score, 2),
        brightness=round(brightness, 2),
        leaf_area_ratio=round(leaf_area_ratio, 4),
        is_blurry=is_blurry,
        is_lighting_poor=is_lighting_poor,
        is_leaf_detected=is_leaf_detected,
        guidance_message=guidance,
    )


def extract_leaf_crops(img_bgr: np.ndarray, max_leaves: int = 5) -> List[Tuple[np.ndarray, Tuple[int, int, int, int]]]:
    """Detect separate leaf contours for multi-leaf scanning; falls back to full image if single."""
    mask = compute_leaf_mask(img_bgr)
    contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)

    img_area = float(img_bgr.shape[0] * img_bgr.shape[1])
    min_contour_area = img_area * 0.04
    h, w = img_bgr.shape[:2]

    crops: List[Tuple[np.ndarray, Tuple[int, int, int, int]]] = []
    valid_contours = [c for c in contours if cv2.contourArea(c) >= min_contour_area]
    valid_contours.sort(key=cv2.contourArea, reverse=True)

    for cnt in valid_contours[:max_leaves]:
        x, y, cw, ch = cv2.boundingRect(cnt)
        pad_x = int(cw * 0.08)
        pad_y = int(ch * 0.08)
        x1 = max(0, x - pad_x)
        y1 = max(0, y - pad_y)
        x2 = min(w, x + cw + pad_x)
        y2 = min(h, y + ch + pad_y)
        crop = img_bgr[y1:y2, x1:x2]
        if crop.size > 0:
            crops.append((crop, (x1, y1, x2, y2)))

    if not crops:
        crops.append((img_bgr, (0, 0, w, h)))
    return crops
