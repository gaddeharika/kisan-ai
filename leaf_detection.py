import os
import numpy as np
from PIL import Image

MODEL_PATH = "leaf_model.h5"
CLASS_NAMES_PATH = "models/class_names.txt"

DEFAULT_CLASSES = [
    "Healthy Leaf",
    "Early Blight",
    "Late Blight",
    "Leaf Spot",
    "Powdery Mildew",
]

GUIDANCE_MAP = {
    "Healthy Leaf": "Leaf looks healthy. Maintain balanced irrigation and monitor weekly.",
    "Early Blight": "Remove affected lower leaves, improve airflow, and apply recommended fungicide if needed.",
    "Late Blight": "Isolate infected plants, avoid overhead watering, and consult local agronomy guidance promptly.",
    "Leaf Spot": "Avoid leaf wetness late in the day and treat with a suitable copper or bio-fungicide.",
    "Powdery Mildew": "Ensure good sunlight/spacing and apply sulfur-based or recommended mildew control.",
}


MEASURES_MAP = {
    "Healthy Leaf": [
        "Keep soil moisture steady without waterlogging.",
        "Inspect leaves weekly for early spots or pests.",
        "Maintain balanced nutrients and good air circulation.",
    ],
    "Early Blight": [
        "Prune and remove infected lower leaves away from the field.",
        "Water at the base/root zone instead of overhead leaf wetting.",
        "Space plants properly for airflow and apply an approved fungicide if needed.",
    ],
    "Late Blight": [
        "Isolate or remove severely infected plants promptly to stop spread.",
        "Avoid overhead irrigation and working in wet foliage.",
        "Consult local agricultural extension guidance for timely blight control.",
    ],
    "Leaf Spot": [
        "Remove heavily spotted leaves and avoid watering late in the evening.",
        "Sanitize tools after pruning and maintain proper plant spacing.",
        "Apply a suitable copper or bio-fungicide as recommended for the crop.",
    ],
    "Powdery Mildew": [
        "Improve sunlight exposure and airflow around dense foliage.",
        "Avoid excess nitrogen fertilization that promotes tender growth.",
        "Use a recommended sulfur-based or mildew control spray if spreading.",
    ],
}

_model = None
_class_names = None


def load_class_names():
    global _class_names
    if _class_names is not None:
        return _class_names

    if os.path.exists(CLASS_NAMES_PATH):
        with open(CLASS_NAMES_PATH, "r", encoding="utf-8") as f:
            names = [line.strip() for line in f if line.strip()]
        if names:
            _class_names = names
            return _class_names

    _class_names = DEFAULT_CLASSES
    return _class_names


def get_model():
    global _model
    if _model is not None:
        return _model

    if not os.path.exists(MODEL_PATH):
        return None

    try:
        import tensorflow as tf
        _model = tf.keras.models.load_model(MODEL_PATH)
        return _model
    except Exception:
        return None


def _heuristic_predict(img: Image.Image):
    arr = np.asarray(img.convert("RGB").resize((224, 224)), dtype=np.float32) / 255.0
    r = arr[:, :, 0]
    g = arr[:, :, 1]
    b = arr[:, :, 2]

    yellow_brown_mask = (r > 0.35) & (g > 0.22) & (b < 0.25) & ((r - b) > 0.12)
    dark_spot_mask = (r < 0.22) & (g < 0.22) & (b < 0.22)
    pale_mask = (r > 0.68) & (g > 0.68) & (b > 0.65)

    yellow_brown_ratio = float(np.mean(yellow_brown_mask))
    dark_spot_ratio = float(np.mean(dark_spot_mask))
    pale_ratio = float(np.mean(pale_mask))
    lesion_ratio = yellow_brown_ratio + dark_spot_ratio

    if pale_ratio > 0.18:
        label = "Powdery Mildew"
        confidence = round(min(94.0, 65.0 + pale_ratio * 120), 1)
    elif lesion_ratio > 0.10:
        if dark_spot_ratio > yellow_brown_ratio * 1.1:
            label = "Late Blight"
        elif yellow_brown_ratio > 0.16:
            label = "Early Blight"
        else:
            label = "Leaf Spot"
        confidence = round(min(93.0, 62.0 + lesion_ratio * 140), 1)
    else:
        label = "Healthy Leaf"
        confidence = round(max(65.0, min(92.0, 88.0 - lesion_ratio * 100)), 1)

    return {
        "label": label,
        "confidence": confidence,
        "guidance": GUIDANCE_MAP.get(label, "Monitor crop health regularly."),
        "measures": MEASURES_MAP.get(label, ["Monitor the crop closely, remove damaged leaves if safe, and consult a local agronomy advisor."]),
        "mode": "heuristic_fallback",
    }


def predict_leaf_disease(image_path: str):
    img = Image.open(image_path)
    model = get_model()
    classes = load_class_names()

    if model is not None:
        input_shape = model.input_shape
        height = input_shape[1] or 224
        width = input_shape[2] or 224

        resized = img.convert("RGB").resize((width, height))
        arr = np.asarray(resized, dtype=np.float32) / 255.0
        batch = np.expand_dims(arr, axis=0)

        preds = model.predict(batch, verbose=0)[0]
        idx = int(np.argmax(preds))
        label = classes[idx] if idx < len(classes) else f"Class_{idx}"
        confidence = round(float(preds[idx]) * 100.0, 2)

        return {
            "label": label,
            "confidence": confidence,
            "guidance": GUIDANCE_MAP.get(label, "Consult agricultural specialist for verification."),
            "measures": MEASURES_MAP.get(label, ["Monitor the crop closely, remove damaged leaves if safe, and consult a local agronomy advisor."]),
            "mode": "keras_model",
        }

    return _heuristic_predict(img)


def predict_leaf(image_path: str):
    return predict_leaf_disease(image_path)
