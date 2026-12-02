"""LSB-k: osadzanie i ekstrakcja k najmlodszych bitow (k = 1 lub 2).

Uogolnienie funkcji embed_lsb / extract_lsb z Laboratorium 1.
Dziala na dowolnej tablicy uint8 (obraz L: (H, W), obraz RGB: (H, W, 3));
probki sa przegladane sekwencyjnie w kolejnosci row-major (C-order).
Grupa k bitow trafia do jednej probki, pierwszy bit grupy jest starszy (MSB-first).
"""
from __future__ import annotations

import numpy as np

SUPPORTED_K = (1, 2)


def _check_k(k: int) -> int:
    if not isinstance(k, (int, np.integer)) or isinstance(k, bool):
        raise TypeError("k must be an integer")
    if int(k) not in SUPPORTED_K:
        raise ValueError(f"k must be one of {SUPPORTED_K}")
    return int(k)


def _check_image(img: np.ndarray, name: str) -> None:
    if not isinstance(img, np.ndarray):
        raise TypeError(f"{name} must be a numpy array")
    if img.dtype != np.uint8:
        raise TypeError(f"{name}.dtype must be uint8")
    if img.ndim not in (2, 3) or img.size == 0:
        raise ValueError(f"{name} must be a nonempty 2D or 3D array")


def capacity_bits(shape: tuple[int, ...], k: int) -> int:
    """Pojemnosc surowa w bitach: k bitow na kazda probke."""
    k = _check_k(k)
    return int(np.prod(shape)) * k


def capacity_payload_bytes(shape: tuple[int, ...], k: int, overhead: int = 40) -> int:
    """Pojemnosc uzyteczna w bajtach po odjeciu narzutu ramki (magic+dlugosc+HMAC)."""
    return max(0, capacity_bits(shape, k) // 8 - overhead)


def bits_to_symbols(bits: np.ndarray, k: int) -> np.ndarray:
    """Grupuje bity po k (dopelnia zerami do wielokrotnosci k), MSB-first."""
    k = _check_k(k)
    b = np.asarray(bits, dtype=np.uint8).ravel()
    pad = (-b.size) % k
    if pad:
        b = np.concatenate([b, np.zeros(pad, dtype=np.uint8)])
    groups = b.reshape(-1, k)
    weights = (1 << np.arange(k - 1, -1, -1)).astype(np.uint8)
    return (groups * weights).sum(axis=1).astype(np.uint8)


def symbols_to_bits(symbols: np.ndarray, k: int) -> np.ndarray:
    k = _check_k(k)
    s = np.asarray(symbols, dtype=np.uint8).ravel()
    shifts = np.arange(k - 1, -1, -1, dtype=np.uint8)
    return ((s[:, None] >> shifts) & 1).astype(np.uint8).ravel()


def embed_lsb_k(cover: np.ndarray, bits: np.ndarray, k: int) -> np.ndarray:
    """Zwraca kopie covera z ladunkiem w k najmlodszych bitach kolejnych probek.

    Regula dla probki x i symbolu s (k bitow): x' = (x & ~(2^k - 1)) | s.
    Wejscie nie jest modyfikowane.
    """
    k = _check_k(k)
    _check_image(cover, "cover")
    bits = np.asarray(bits)
    if bits.ndim != 1:
        raise ValueError("bits must be a 1D array")
    if not np.all((bits == 0) | (bits == 1)):
        raise ValueError("bits must be 0 or 1 only")
    if bits.size > capacity_bits(cover.shape, k):
        raise ValueError("bit payload exceeds image capacity")

    symbols = bits_to_symbols(bits, k)
    mask = np.uint8(0xFF ^ ((1 << k) - 1))
    result = cover.copy()
    flat = result.reshape(-1)
    n = symbols.size
    flat[:n] = (flat[:n] & mask) | symbols
    return result


def extract_lsb_k(stego: np.ndarray, nbits: int, k: int) -> np.ndarray:
    """Odczytuje nbits bitow (uint8) z k najmlodszych bitow kolejnych probek."""
    k = _check_k(k)
    _check_image(stego, "stego")
    if not isinstance(nbits, (int, np.integer)) or isinstance(nbits, bool):
        raise TypeError("nbits must be an integer")
    if nbits < 0:
        raise ValueError("nbits must be nonnegative")
    if nbits > capacity_bits(stego.shape, k):
        raise ValueError("nbits exceeds image capacity")
    nsamples = -(-int(nbits) // k)
    symbols = stego.reshape(-1)[:nsamples] & np.uint8((1 << k) - 1)
    return symbols_to_bits(symbols, k)[: int(nbits)]


def extractor(k: int):
    """Adapter do read_frame: f(image, nbits) -> bits."""
    k = _check_k(k)
    return lambda image, nbits: extract_lsb_k(image, nbits, k)
