"""MobileNetV3 transfer learning CNN, confidence calibration, and Grad-CAM for LeafScan AI."""

from __future__ import annotations

from typing import Tuple

import cv2
import numpy as np
import tensorflow as tf


def build_leafscan_model(
    num_classes: int,
    img_size: Tuple[int, int] = (224, 224),
    dropout_rate: float = 0.3,
    trainable_backbone: bool = False,
) -> Tuple[tf.keras.Model, tf.keras.Model]:
    """Build a MobileNetV3Large classifier returning logits (for calibration) and probabilities.

    Returns:
        model: Compiled-ready Keras model outputting probabilities (softmax).
        base_model: Backbone reference for controlled fine-tuning.
    """
    inputs = tf.keras.Input(shape=(img_size[0], img_size[1], 3), name="leaf_image")
    base_model = tf.keras.applications.MobileNetV3Large(
        input_shape=(img_size[0], img_size[1], 3),
        include_top=False,
        weights="imagenet",
        include_preprocessing=True,
    )
    base_model.trainable = trainable_backbone

    x = base_model(inputs, training=False)
    x = tf.keras.layers.GlobalAveragePooling2D(name="gap")(x)
    x = tf.keras.layers.BatchNormalization(name="head_bn")(x)
    x = tf.keras.layers.Dropout(dropout_rate, name="head_dropout")(x)
    logits = tf.keras.layers.Dense(num_classes, name="logits")(x)
    probs = tf.keras.layers.Activation("softmax", name="probabilities")(logits)

    model = tf.keras.Model(inputs=inputs, outputs=probs, name="leafscan_mobilenetv3")
    return model, base_model


def unfreeze_top_layers(base_model: tf.keras.Model, fine_tune_from: int = -40) -> None:
    """Unfreeze the top layers of MobileNetV3 while keeping BatchNorm layers frozen."""
    base_model.trainable = True
    for layer in base_model.layers[:fine_tune_from]:
        layer.trainable = False
    for layer in base_model.layers[fine_tune_from:]:
        if isinstance(layer, tf.keras.layers.BatchNormalization):
            layer.trainable = False


def extract_logits_model(model: tf.keras.Model) -> tf.keras.Model:
    """Return a sub-model outputting pre-softmax logits for temperature scaling."""
    logits_layer = model.get_layer("logits").output
    return tf.keras.Model(inputs=model.input, outputs=logits_layer, name="leafscan_logits")


def fit_temperature(logits: np.ndarray, labels: np.ndarray, lr: float = 0.01, steps: int = 300) -> float:
    """Fit scalar temperature T > 0 on validation logits by minimizing NLL."""
    temperature = tf.Variable(1.0, dtype=tf.float32)
    logits_t = tf.constant(logits, dtype=tf.float32)
    labels_t = tf.constant(labels, dtype=tf.int32)
    optimizer = tf.keras.optimizers.Adam(learning_rate=lr)

    for _ in range(steps):
        with tf.GradientTape() as tape:
            scaled = logits_t / tf.maximum(temperature, 1e-3)
            nll = tf.reduce_mean(
                tf.nn.sparse_softmax_cross_entropy_with_logits(labels=labels_t, logits=scaled)
            )
        grads = tape.gradient(nll, [temperature])
        optimizer.apply_gradients(zip(grads, [temperature]))
        temperature.assign(tf.clip_by_value(temperature, 0.2, 10.0))

    return float(temperature.numpy())


def apply_temperature_scaling(logits: np.ndarray, temperature: float) -> np.ndarray:
    """Apply temperature scaling to logits and return calibrated softmax probabilities."""
    scaled = logits / max(float(temperature), 1e-3)
    exp_s = np.exp(scaled - np.max(scaled, axis=-1, keepdims=True))
    return exp_s / np.sum(exp_s, axis=-1, keepdims=True)


def expected_calibration_error(probs: np.ndarray, labels: np.ndarray, n_bins: int = 15) -> float:
    """Compute Expected Calibration Error (ECE) across confidence bins."""
    confidences = np.max(probs, axis=1)
    predictions = np.argmax(probs, axis=1)
    accuracies = (predictions == labels).astype(np.float32)

    bin_boundaries = np.linspace(0.0, 1.0, n_bins + 1)
    ece = 0.0
    n = len(labels)
    if n == 0:
        return 0.0

    for i in range(n_bins):
        in_bin = (confidences > bin_boundaries[i]) & (confidences <= bin_boundaries[i + 1])
        prop = np.mean(in_bin)
        if prop > 0:
            acc_in_bin = np.mean(accuracies[in_bin])
            conf_in_bin = np.mean(confidences[in_bin])
            ece += np.abs(acc_in_bin - conf_in_bin) * prop
    return float(ece)


def compute_gradcam_heatmap(
    model: tf.keras.Model,
    image_batch: np.ndarray,
    class_index: int,
    backbone_name: str = "MobilenetV3large",
) -> np.ndarray:
    """Compute a normalized Grad-CAM heatmap [0, 1] for `class_index`."""
    backbone = None
    for layer in model.layers:
        if isinstance(layer, tf.keras.Model) and "mobilenet" in layer.name.lower():
            backbone = layer
            break
    if backbone is None:
        raise ValueError(f"Could not locate MobileNetV3 backbone layer (expected '{backbone_name}').")

    # Find last 4D conv/activation output in backbone
    last_conv_layer = None
    for layer in reversed(backbone.layers):
        if len(layer.output.shape) == 4:
            last_conv_layer = layer
            break
    if last_conv_layer is None:
        raise ValueError("No 4D feature map layer found in backbone for Grad-CAM.")

    grad_model = tf.keras.Model(
        inputs=backbone.input,
        outputs=[last_conv_layer.output, backbone.output],
    )

    # Head layers after backbone
    gap_layer = model.get_layer("gap")
    bn_layer = model.get_layer("head_bn")
    logits_layer = model.get_layer("logits")

    img_tensor = tf.cast(image_batch, tf.float32)
    with tf.GradientTape() as tape:
        conv_outputs, backbone_out = grad_model(img_tensor, training=False)
        tape.watch(conv_outputs)
        x = gap_layer(backbone_out)
        x = bn_layer(x, training=False)
        logits = logits_layer(x)
        target_score = logits[:, class_index]

    grads = tape.gradient(target_score, conv_outputs)
    if grads is None:
        return np.zeros((image_batch.shape[1], image_batch.shape[2]), dtype=np.float32)

    pooled_grads = tf.reduce_mean(grads, axis=(0, 1, 2))
    conv_map = conv_outputs[0]
    heatmap = tf.reduce_sum(conv_map * pooled_grads, axis=-1)
    heatmap = tf.nn.relu(heatmap)
    max_val = tf.reduce_max(heatmap)
    if max_val > 0:
        heatmap = heatmap / max_val
    heatmap_np = heatmap.numpy().astype(np.float32)
    return cv2.resize(heatmap_np, (image_batch.shape[2], image_batch.shape[1]))


def overlay_gradcam(image_rgb_uint8: np.ndarray, heatmap: np.ndarray, alpha: float = 0.4) -> np.ndarray:
    """Overlay a [0, 1] Grad-CAM heatmap onto an RGB uint8 image."""
    heatmap_uint8 = np.uint8(255 * np.clip(heatmap, 0.0, 1.0))
    jet_bgr = cv2.applyColorMap(heatmap_uint8, cv2.COLORMAP_JET)
    jet_rgb = cv2.cvtColor(jet_bgr, cv2.COLOR_BGR2RGB)
    overlay = cv2.addWeighted(image_rgb_uint8, 1.0 - alpha, jet_rgb, alpha, 0)
    return overlay
