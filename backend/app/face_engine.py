from io import BytesIO

import cv2
import numpy as np
from PIL import Image


VECTOR_SIZE = 384


def _load_image(image_bytes: bytes) -> Image.Image:
    return Image.open(BytesIO(image_bytes)).convert("RGB")


def detect_face(image: Image.Image) -> tuple[Image.Image, dict]:
    array = np.array(image)
    gray = cv2.cvtColor(array, cv2.COLOR_RGB2GRAY)
    cascade = cv2.CascadeClassifier(cv2.data.haarcascades + "haarcascade_frontalface_default.xml")
    faces = cascade.detectMultiScale(gray, scaleFactor=1.1, minNeighbors=5, minSize=(40, 40))

    if len(faces) == 0:
        return image, {"x": 0, "y": 0, "w": image.width, "h": image.height, "detected": False}

    x, y, w, h = max(faces, key=lambda item: item[2] * item[3])
    pad = int(max(w, h) * 0.18)
    left = max(0, x - pad)
    top = max(0, y - pad)
    right = min(image.width, x + w + pad)
    bottom = min(image.height, y + h + pad)
    return image.crop((left, top, right, bottom)), {
        "x": int(left),
        "y": int(top),
        "w": int(right - left),
        "h": int(bottom - top),
        "detected": True,
    }


def _histogram_features(face: Image.Image) -> np.ndarray:
    rgb = np.array(face.resize((64, 64))).astype("float32") / 255.0
    hist_parts = []
    for channel in range(3):
        hist, _ = np.histogram(rgb[:, :, channel], bins=16, range=(0.0, 1.0), density=True)
        hist_parts.append(hist.astype("float32"))
    return np.concatenate(hist_parts)


def _shape_features(face: Image.Image) -> np.ndarray:
    gray = np.array(face.convert("L").resize((32, 32))).astype("float32") / 255.0
    small = cv2.resize(gray, (16, 16), interpolation=cv2.INTER_AREA).reshape(-1)
    gx = cv2.Sobel(gray, cv2.CV_32F, 1, 0, ksize=3)
    gy = cv2.Sobel(gray, cv2.CV_32F, 0, 1, ksize=3)
    magnitude, angle = cv2.cartToPolar(gx, gy, angleInDegrees=False)
    bins = np.linspace(0, 2 * np.pi, 33)
    grad_hist, _ = np.histogram(angle, bins=bins, weights=magnitude, density=True)
    return np.concatenate([small, grad_hist.astype("float32")])


def embedding_from_bytes(image_bytes: bytes) -> tuple[list[float], dict]:
    image = _load_image(image_bytes)
    face, bbox = detect_face(image)
    features = np.concatenate([_shape_features(face), _histogram_features(face)]).astype("float32")
    if features.size < VECTOR_SIZE:
        features = np.pad(features, (0, VECTOR_SIZE - features.size))
    else:
        features = features[:VECTOR_SIZE]
    norm = np.linalg.norm(features)
    if norm > 0:
        features = features / norm
    return features.tolist(), bbox

