"""Grad-CAM visualization for highlighting leaf regions influencing model predictions."""

from __future__ import annotations

import cv2
import numpy as np
import tensorflow as tf


GRADCAM_DISCLAIMER = (
    "Grad-CAM highlights image regions that influenced the model's prediction. "
    "It does not independently confirm a disease diagnosis or measure disease severity."
)


def compute_gradcam_overlay(
    model: tf.keras.Model,
    image_batch: np.ndarray,
    rgb_uint8: np.ndarray,
    class_idx: int,
    alpha: float = 0.4,
) -> np.ndarray:
    """Compute Grad-CAM heatmap overlay (RGB uint8) for the predicted class."""
    backbone = next((l for l in model.layers if isinstance(l, tf.keras.Model)), None)
    if backbone is None:
        return rgb_uint8

    last_conv = next((l for l in reversed(backbone.layers) if len(l.output.shape) == 4), None)
    if last_conv is None:
        return rgb_uint8

    grad_model = tf.keras.Model(inputs=backbone.input, outputs=[last_conv.output, backbone.output])
    gap = model.get_layer("gap")
    bn = model.get_layer("head_bn")
    logits_layer = model.get_layer("logits")

    with tf.GradientTape() as tape:
        conv_out, bb_out = grad_model(tf.cast(image_batch, tf.float32), training=False)
        tape.watch(conv_out)
        x = bn(gap(bb_out), training=False)
        logits = logits_layer(x)
        score = logits[:, class_idx]

    grads = tape.gradient(score, conv_out)
    if grads is None:
        return rgb_uint8

    weights = tf.reduce_mean(grads, axis=(0, 1, 2))
    heatmap = tf.nn.relu(tf.reduce_sum(conv_out[0] * weights, axis=-1))
    max_val = tf.reduce_max(heatmap)
    if max_val > 0:
        heatmap = heatmap / max_val

    hm = cv2.resize(heatmap.numpy().astype(np.float32), (rgb_uint8.shape[1], rgb_uint8.shape[0]))
    hm_uint8 = np.uint8(255 * np.clip(hm, 0.0, 1.0))
    jet_rgb = cv2.cvtColor(cv2.applyColorMap(hm_uint8, cv2.COLORMAP_JET), cv2.COLOR_BGR2RGB)
    return cv2.addWeighted(rgb_uint8, 1.0 - alpha, jet_rgb, alpha, 0)
