"""Proste detektory histogramowe (rozszerzenie Lab 3).

To wskazniki dydaktyczne, a nie wspolczesne steganalizatory.
"""
from __future__ import annotations

import math

import numpy as np


def histogram(image: np.ndarray) -> np.ndarray:
    return np.bincount(image.ravel(), minlength=256).astype(np.int64)


def pair_balance_score(image: np.ndarray) -> float:
    """Z Lab 3: score = 1 - sum_i |h[2i] - h[2i+1]| / N, zakres [0, 1].

    LSB-1 (i LSB-2, bo tez losuje bit 0) wyrownuje pary wartosci (2i, 2i+1).
    """
    h = histogram(image)
    diff = np.abs(h[0::2] - h[1::2])
    return float(1.0 - diff.sum() / image.size)


def quad_balance_score(image: np.ndarray) -> float:
    """Wskaznik ukierunkowany na LSB-2: wyrownanie czworek (4i .. 4i+3).

    D = sum_i sum_{j in 4i..4i+3} |h[j] - mean(h[4i..4i+3])|.
    Maksymalnie D = 1.5*N (cala czworka w jednym kubelku), wiec
    score = 1 - D / (1.5*N) nalezy do [0, 1]; wyzej = bardziej wyrownane czworki.
    """
    h = histogram(image).reshape(64, 4).astype(np.float64)
    dev = np.abs(h - h.mean(axis=1, keepdims=True)).sum()
    return float(1.0 - dev / (1.5 * image.size))


DETECTORS = {
    "pair_balance": pair_balance_score,
    "quad_balance": quad_balance_score,
}


def calibrate_threshold(cover_scores, target_fpr: float = 0.10) -> float:
    """Prog z Lab 3: tylko na coverach z calibration; score >= prog -> stego."""
    scores = sorted(cover_scores)
    n = len(scores)
    max_fp = math.floor(target_fpr * n)
    if max_fp >= n:
        return float(scores[0])
    return float(np.nextafter(scores[n - max_fp - 1], np.inf))


def confusion_metrics(y_true, y_pred) -> dict:
    tp = sum(1 for t, p in zip(y_true, y_pred) if t == 1 and p == 1)
    tn = sum(1 for t, p in zip(y_true, y_pred) if t == 0 and p == 0)
    fp = sum(1 for t, p in zip(y_true, y_pred) if t == 0 and p == 1)
    fn = sum(1 for t, p in zip(y_true, y_pred) if t == 1 and p == 0)

    def div(a, b):
        return float(a / b) if b else float("nan")

    return {
        "TP": tp, "TN": tn, "FP": fp, "FN": fn,
        "TPR": div(tp, tp + fn), "FPR": div(fp, fp + tn),
        "accuracy": div(tp + tn, tp + tn + fp + fn),
    }
