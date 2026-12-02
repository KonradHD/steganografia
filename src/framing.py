"""Ramka ladunku z HMAC-SHA256 (na podstawie lab1/helpers.py).

Roznica wzgledem Lab 1: read_frame przyjmuje pojemnosc w bitach, bo dla LSB-2
pojemnosc to 2*N, a nie N bitow. Ramka uwierzytelnia, ale NIE szyfruje ladunku.
"""
from __future__ import annotations

import hmac
import struct

import numpy as np

MAGIC = b"STG1"
OVERHEAD = 40  # magic(4) + dlugosc(4) + HMAC-SHA256(32)
DEMO_KEY = b"lab-only-shared-key-not-for-real-use"


def to_bits(data: bytes) -> np.ndarray:
    return np.unpackbits(np.frombuffer(data, dtype=np.uint8), bitorder="big")


def from_bits(bits: np.ndarray) -> bytes:
    b = np.asarray(bits)
    if b.ndim != 1 or len(b) % 8 or not np.all((b == 0) | (b == 1)):
        raise ValueError("Expected full bytes represented by 0/1 bits.")
    return np.packbits(b.astype(np.uint8), bitorder="big").tobytes()


def pack_frame(payload: bytes, key: bytes = DEMO_KEY) -> bytes:
    if not isinstance(payload, bytes) or not key:
        raise ValueError("A byte payload and a nonempty key are required.")
    header = MAGIC + struct.pack(">I", len(payload))
    return header + payload + hmac.digest(key, header + payload, "sha256")


def frame_size(header: bytes, capacity_bytes: int) -> int:
    if len(header) != 8 or header[:4] != MAGIC:
        raise ValueError("Bad header; extraction or framing failed.")
    size = struct.unpack(">I", header[4:])[0] + OVERHEAD
    if size > capacity_bytes:
        raise ValueError("Declared frame exceeds the carrier capacity.")
    return size


def unpack_frame(frame: bytes, key: bytes = DEMO_KEY) -> bytes:
    total = frame_size(frame[:8], len(frame))
    if total != len(frame):
        raise ValueError("Unexpected frame length.")
    content, tag = frame[:-32], frame[-32:]
    if not hmac.compare_digest(hmac.digest(key, content, "sha256"), tag):
        raise ValueError("Authentication failed: wrong key OR modified frame.")
    return content[8:]


def read_frame(image: np.ndarray, extract_fn, capacity_bits: int, key: bytes = DEMO_KEY) -> bytes:
    """Najpierw odczytuje 8-bajtowy naglowek, sprawdza dlugosc, potem cala ramke."""
    header = from_bits(extract_fn(image, 64))
    length = frame_size(header, capacity_bits // 8)
    return unpack_frame(from_bits(extract_fn(image, 8 * length)), key)
