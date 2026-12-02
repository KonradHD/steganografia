"""Kanaly transmisji (jak w Lab 1 i Lab 2) oraz wczytywanie/zapis obrazow."""
from __future__ import annotations

import io
from pathlib import Path

import numpy as np
from PIL import Image


def load_image(path: Path) -> np.ndarray:
    """Wczytuje obraz jako uint8: L -> (H, W), pozostale -> RGB (H, W, 3)."""
    with Image.open(path) as im:
        if im.mode == "L":
            return np.array(im, dtype=np.uint8)
        return np.array(im.convert("RGB"), dtype=np.uint8)


def save_image(array: np.ndarray, path: Path) -> None:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    Image.fromarray(np.asarray(array, dtype=np.uint8)).save(path)


def _mode(image: np.ndarray) -> str:
    return "L" if image.ndim == 2 else "RGB"


def unchanged(image: np.ndarray) -> np.ndarray:
    return image.copy()


def png_roundtrip(image: np.ndarray) -> np.ndarray:
    buf = io.BytesIO()
    Image.fromarray(image).save(buf, format="PNG")
    buf.seek(0)
    with Image.open(buf) as im:
        return np.array(im.convert(_mode(image)), dtype=np.uint8)


def jpeg_roundtrip(image: np.ndarray, quality: int) -> np.ndarray:
    """quality to parametr enkodera Pillow, nie procent kompresji."""
    buf = io.BytesIO()
    Image.fromarray(image).save(buf, format="JPEG", quality=int(quality))
    buf.seek(0)
    with Image.open(buf) as im:
        return np.array(im.convert(_mode(image)), dtype=np.uint8)


CHANNELS = {
    "bez_zmian": unchanged,
    "PNG": png_roundtrip,
    "JPEG95": lambda img: jpeg_roundtrip(img, 95),
    "JPEG75": lambda img: jpeg_roundtrip(img, 75),
}
