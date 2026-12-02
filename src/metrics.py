"""Metryki jakosci i poprawnosci (MSE/PSNR/BER z Lab 1, plus max|D|, SSIM)."""
from __future__ import annotations

import numpy as np
from scipy.ndimage import uniform_filter


def mse_psnr(original: np.ndarray, changed: np.ndarray) -> tuple[float, float]:
    """MSE i PSNR (MAX=255). Konwersja do float przed odejmowaniem; MSE=0 -> PSNR=inf."""
    a = np.asarray(original, dtype=np.float64)
    b = np.asarray(changed, dtype=np.float64)
    if a.shape != b.shape:
        raise ValueError("original and changed must have equal shape")
    if a.size == 0:
        raise ValueError("arrays must be nonempty")
    mse = float(np.mean((a - b) ** 2))
    psnr = float("inf") if mse == 0.0 else float(10.0 * np.log10(255.0 ** 2 / mse))
    return mse, psnr


def ber(expected: np.ndarray, actual: np.ndarray) -> float:
    a = np.asarray(expected).ravel()
    b = np.asarray(actual).ravel()
    if a.shape != b.shape or a.size == 0:
        raise ValueError("BER requires equal-length, aligned, nonempty bit arrays")
    return float(np.mean(a != b))


def max_abs_diff(original: np.ndarray, changed: np.ndarray) -> int:
    return int(np.max(np.abs(original.astype(np.int16) - changed.astype(np.int16))))


def changed_samples(original: np.ndarray, changed: np.ndarray) -> int:
    return int(np.count_nonzero(original != changed))


def ssim(original: np.ndarray, changed: np.ndarray, win: int = 7) -> float:
    """Uproszczony SSIM (okno jednorodne win x win, L=255); dla RGB srednia po kanalach."""
    a = np.asarray(original, dtype=np.float64)
    b = np.asarray(changed, dtype=np.float64)
    if a.shape != b.shape:
        raise ValueError("shape mismatch")
    if a.ndim == 3:
        return float(np.mean([ssim(a[..., c], b[..., c], win) for c in range(a.shape[2])]))
    c1, c2 = (0.01 * 255) ** 2, (0.03 * 255) ** 2
    mu_a, mu_b = uniform_filter(a, win), uniform_filter(b, win)
    var_a = uniform_filter(a * a, win) - mu_a ** 2
    var_b = uniform_filter(b * b, win) - mu_b ** 2
    cov = uniform_filter(a * b, win) - mu_a * mu_b
    s = ((2 * mu_a * mu_b + c1) * (2 * cov + c2)) / ((mu_a ** 2 + mu_b ** 2 + c1) * (var_a + var_b + c2))
    return float(np.mean(s))


def theoretical_mse(bpp: float, k: int) -> float:
    """Oczekiwane MSE przy losowym ladunku i rownomiernych niskich bitach covera.

    Na zmodyfikowana probke: E[(a-b)^2] = 2*Var(U{0..2^k-1}) -> 0.5 (k=1), 2.5 (k=2).
    Ulamek zmodyfikowanych probek = bpp / k.
    """
    per_sample = {1: 0.5, 2: 2.5}[k]
    return per_sample * bpp / k


def theoretical_psnr(bpp: float, k: int) -> float:
    m = theoretical_mse(bpp, k)
    return float("inf") if m == 0 else float(10 * np.log10(255.0 ** 2 / m))
