"""Eksperymenty E1-E6: porownanie LSB-1 i LSB-2.

Uruchomienie (z katalogu mini-projekt):
    python -m src.experiments            # wszystkie eksperymenty
    python -m src.experiments e2 e5      # wybrane
Wyniki: results/*.csv, results/figures/*.png
"""
from __future__ import annotations

import argparse
import csv
import math
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

from .channels import CHANNELS, load_image  # noqa: E402
from .framing import OVERHEAD, pack_frame, read_frame, to_bits  # noqa: E402
from .lsb import capacity_bits, capacity_payload_bytes, embed_lsb_k, extract_lsb_k, extractor  # noqa: E402
from .metrics import (ber, changed_samples, max_abs_diff, mse_psnr, ssim,  # noqa: E402
                      theoretical_mse, theoretical_psnr)
from .steganalysis import DETECTORS, calibrate_threshold, confusion_metrics, histogram  # noqa: E402

SEED = 2026
ROOT = Path(__file__).resolve().parents[1]
LABS = ROOT.parent
RESULTS = ROOT / "results"
FIGS = RESULTS / "figures"

IMAGES = {
    "obraz": LABS / "lab1" / "obraz.png",
    "texture": LABS / "lab2_dct_project" / "data" / "texture.png",
    "edges": LABS / "lab2_dct_project" / "data" / "edges.png",
    "gradient": LABS / "lab2_dct_project" / "data" / "gradient.png",
    "kwadrat0": LABS / "lab1" / "kwadrat0.png",
    "kwadrat1": LABS / "lab1" / "kwadrat1.png",
    "kwadrat2": LABS / "lab1" / "kwadrat2.png",
    "kwadrat3": LABS / "lab1" / "kwadrat3.png",
}
LAB3_MANIFEST = LABS / "lab3" / "data" / "manifest.csv"
LAB3_IMAGES = LABS / "lab3" / "data" / "images"

BPP_COMMON = (0.1, 0.25, 0.5, 0.75, 1.0)
BPP_LSB2_ONLY = (1.25, 1.5, 1.75, 2.0)
COLORS = {1: "#1f6fb4", 2: "#d1495b"}
MESSAGE = "To jest tajna wiadomość do porównania LSB-1 i LSB-2: ąężśćź".encode("utf-8")


# ---------------------------------------------------------------- utils
def write_csv(rows: list[dict], path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    print(f"  zapisano {path.relative_to(ROOT)} ({len(rows)} wierszy)")


def random_bits(n: int, rng: np.random.Generator) -> np.ndarray:
    return rng.integers(0, 2, size=n, dtype=np.uint8)


def nbits_for(bpp: float, image: np.ndarray) -> int:
    return int(round(bpp * image.size))


def load_all() -> dict[str, np.ndarray]:
    return {name: load_image(p) for name, p in IMAGES.items()}


def savefig(fig, name: str) -> None:
    FIGS.mkdir(parents=True, exist_ok=True)
    fig.tight_layout()
    fig.savefig(FIGS / name, dpi=150)
    plt.close(fig)
    print(f"  zapisano results/figures/{name}")


def fmt(x: float, nd: int = 6):
    return x if isinstance(x, str) or math.isinf(x) else round(float(x), nd)


# ---------------------------------------------------------------- E1
def e1_capacity(images):
    print("E1: pojemnosc")
    rows = []
    for name, img in images.items():
        for k in (1, 2):
            rows.append({
                "image": name, "shape": "x".join(map(str, img.shape)), "samples_N": img.size, "k": k,
                "capacity_bits": capacity_bits(img.shape, k),
                "capacity_payload_bytes": capacity_payload_bytes(img.shape, k, OVERHEAD),
            })
    write_csv(rows, RESULTS / "e1_pojemnosc.csv")
    return rows


# ---------------------------------------------------------------- E2
def e2_quality(images):
    print("E2: jakosc vs ladunek")
    rows = []
    for name, img in images.items():
        for k in (1, 2):
            bpps = BPP_COMMON + (BPP_LSB2_ONLY if k == 2 else ())
            for bpp in bpps:
                rng = np.random.default_rng(SEED)
                bits = random_bits(nbits_for(bpp, img), rng)
                stego = embed_lsb_k(img, bits, k)
                mse, psnr = mse_psnr(img, stego)
                rows.append({
                    "image": name, "k": k, "bpp": bpp, "bits": bits.size,
                    "used_samples": -(-bits.size // k),
                    "changed_samples": changed_samples(img, stego),
                    "max_abs_diff": max_abs_diff(img, stego),
                    "mse": fmt(mse), "psnr_db": fmt(psnr, 3),
                    "mse_theory": fmt(theoretical_mse(bpp, k)),
                    "psnr_theory_db": fmt(theoretical_psnr(bpp, k), 3),
                    "ssim": fmt(ssim(img, stego)),
                    "ber": ber(bits, extract_lsb_k(stego, bits.size, k)),
                })
    write_csv(rows, RESULTS / "e2_jakosc.csv")

    # Wykres PSNR vs bpp
    names = list(images)
    cols = 4
    fig, axes = plt.subplots(math.ceil(len(names) / cols), cols, figsize=(16, 7.5), sharey=True)
    for ax, name in zip(axes.ravel(), names):
        for k in (1, 2):
            r = [x for x in rows if x["image"] == name and x["k"] == k]
            bpp = [x["bpp"] for x in r]
            ax.plot(bpp, [x["psnr_db"] for x in r], "o-", color=COLORS[k], label=f"LSB-{k} (pomiar)")
            ax.plot(bpp, [x["psnr_theory_db"] for x in r], "--", color=COLORS[k], alpha=0.6,
                    label=f"LSB-{k} (teoria)")
        ax.set_title(name)
        ax.set_xlabel("ładunek [bpp]")
        ax.grid(alpha=0.3)
    for ax in axes[:, 0]:
        ax.set_ylabel("PSNR [dB]")
    axes.ravel()[0].legend(fontsize=8)
    fig.suptitle("E2: PSNR w funkcji ładunku — LSB-1 vs LSB-2")
    savefig(fig, "e2_psnr_vs_bpp.png")

    # Roznica PSNR przy rownym ladunku
    delta = []
    for name in names:
        for bpp in BPP_COMMON:
            p1 = next(x for x in rows if x["image"] == name and x["k"] == 1 and x["bpp"] == bpp)
            p2 = next(x for x in rows if x["image"] == name and x["k"] == 2 and x["bpp"] == bpp)
            delta.append({"image": name, "bpp": bpp, "psnr_lsb1_db": p1["psnr_db"],
                          "psnr_lsb2_db": p2["psnr_db"],
                          "delta_db": round(p1["psnr_db"] - p2["psnr_db"], 3),
                          "ssim_lsb1": p1["ssim"], "ssim_lsb2": p2["ssim"]})
    write_csv(delta, RESULTS / "e2_rowny_ladunek.csv")
    return rows


# ---------------------------------------------------------------- E3
def _gray(img):
    return img if img.ndim == 2 else img[..., 0]


def e3_visual(images):
    print("E3: wizualizacje")
    rng_bits = {}
    for name in ("texture", "gradient", "obraz", "kwadrat0"):
        img = images[name]
        stegos = {}
        for k in (1, 2):
            rng = np.random.default_rng(SEED)
            stegos[k] = embed_lsb_k(img, random_bits(capacity_bits(img.shape, k), rng), k)
        rng_bits[name] = stegos

        # obraz roznicowy, wzmocniony do pelnej skali
        fig, axes = plt.subplots(1, 3, figsize=(13, 4.6))
        axes[0].imshow(img, cmap="gray" if img.ndim == 2 else None, vmin=0, vmax=255)
        axes[0].set_title(f"{name}: cover")
        for ax, k in zip(axes[1:], (1, 2)):
            d = np.abs(img.astype(np.int16) - stegos[k].astype(np.int16))
            d = _gray(d) if d.ndim == 3 else d
            ax.imshow(d * (255 // (2 ** k - 1)), cmap="gray", vmin=0, vmax=255)
            ax.set_title(f"|stego − cover| LSB-{k} ×{255 // (2 ** k - 1)} (pełne wypełnienie)")
        for ax in axes:
            ax.axis("off")
        savefig(fig, f"e3_roznica_{name}.png")

    # plaszczyzny bitowe 0 i 1
    for name in ("texture", "gradient"):
        img = images[name]
        rows_ = [("cover", img), ("LSB-1", rng_bits[name][1]), ("LSB-2", rng_bits[name][2])]
        fig, axes = plt.subplots(2, 3, figsize=(11, 7.5))
        for j, (label, arr) in enumerate(rows_):
            for plane in (0, 1):
                axes[plane, j].imshow((_gray(arr) >> plane) & 1, cmap="gray", vmin=0, vmax=1)
                axes[plane, j].set_title(f"{label}: bit {plane}")
                axes[plane, j].axis("off")
        fig.suptitle(f"E3: płaszczyzny bitowe — {name}")
        savefig(fig, f"e3_plaszczyzny_{name}.png")

    # powiekszenie fragmentu gladkiego obrazu z kontrastem rozciagnietym
    for name in ("gradient", "kwadrat0"):
        img = _gray(images[name])
        h, w = img.shape
        sl = (slice(h // 2 - 24, h // 2 + 24), slice(w // 2 - 24, w // 2 + 24))
        crops = [img[sl]] + [_gray(rng_bits[name][k])[sl] for k in (1, 2)]
        lo, hi = int(min(c.min() for c in crops)), int(max(c.max() for c in crops))
        fig, axes = plt.subplots(1, 3, figsize=(12, 4.4))
        for ax, c, t in zip(axes, crops, ("cover", "LSB-1", "LSB-2")):
            ax.imshow(c, cmap="gray", vmin=lo, vmax=max(hi, lo + 1), interpolation="nearest")
            ax.set_title(f"{name} {t} (48×48, kontrast {lo}–{hi})")
            ax.axis("off")
        savefig(fig, f"e3_zoom_{name}.png")


# ---------------------------------------------------------------- E4
def e4_histograms(images):
    print("E4: histogramy")
    # obrazy z nierownym histogramem (gradient/texture maja histogram plaski juz w coverze)
    for name in ("edges", "kwadrat0", "obraz"):
        img = images[name]
        mode = int(np.argmax(histogram(img)))
        lo = int(np.clip((mode // 4) * 4 - 12, 0, 256 - 32))
        stegos = {}
        for k in (1, 2):
            rng = np.random.default_rng(SEED)
            stegos[k] = embed_lsb_k(img, random_bits(capacity_bits(img.shape, k), rng), k)
        rng_ = np.arange(lo, lo + 32)
        fig, axes = plt.subplots(3, 1, figsize=(11, 8), sharex=True)
        for ax, (label, arr) in zip(axes, [("cover", img), ("LSB-1", stegos[1]), ("LSB-2", stegos[2])]):
            h = histogram(arr)[rng_]
            colors = ["#888" if (v // 4) % 2 else "#444" for v in rng_]
            ax.bar(rng_, h, color=colors, width=0.85)
            ax.set_ylabel(label)
            for v in rng_[::4]:
                ax.axvline(v - 0.5, color="#ccc", lw=0.6, zorder=0)
        axes[-1].set_xlabel("wartość próbki (pionowe linie = granice czwórek 4i)")
        fig.suptitle(f"E4: histogram (fragment {lo}–{lo + 31}) — {name}, pełne wypełnienie")
        savefig(fig, f"e4_histogram_{name}.png")


# ---------------------------------------------------------------- E5
E5_RATES = {1: (0.1, 0.4, 0.8), 2: (0.1, 0.4, 0.8, 1.6)}


def _read_manifest():
    with LAB3_MANIFEST.open(encoding="utf-8", newline="") as f:
        return [r for r in csv.DictReader(f) if r["variant"] == "cover"]


def e5_steganalysis():
    print("E5: steganaliza (dane Lab 3, stego generowane z coverow)")
    covers = _read_manifest()
    records = []  # split, family, method, rate, label, scores...
    for r in covers:
        img = load_image(LAB3_IMAGES / r["filename"])
        sid = int(r["source_id"])
        base = {"split": r["split"], "family": r["family"], "source_id": sid}
        records.append({**base, "method": "cover", "rate": 0.0, "label": 0,
                        **{d: f(img) for d, f in DETECTORS.items()}})
        for k, rates in E5_RATES.items():
            for rate in rates:
                rng = np.random.default_rng([SEED, sid, k, int(rate * 100)])
                stego = embed_lsb_k(img, random_bits(nbits_for(rate, img), rng), k)
                records.append({**base, "method": f"LSB-{k}", "rate": rate, "label": 1,
                                **{d: f(stego) for d, f in DETECTORS.items()}})
    write_csv(records, RESULTS / "e5_wyniki_detektorow.csv")

    rows, thresholds = [], {}
    for det in DETECTORS:
        cal = [x[det] for x in records if x["split"] == "calibration" and x["label"] == 0]
        thr = calibrate_threshold(cal, 0.10)
        thresholds[det] = thr
        cal_fpr = sum(s >= thr for s in cal) / len(cal)
        print(f"  prog {det} = {thr:.6f} (FPR kalibracji = {cal_fpr:.2f})")
        for split in ("same_test", "shifted_test"):
            cov = [x for x in records if x["split"] == split and x["label"] == 0]
            for k, rates in E5_RATES.items():
                for rate in rates:
                    st = [x for x in records if x["split"] == split and x["method"] == f"LSB-{k}"
                          and x["rate"] == rate]
                    sample = cov + st
                    m = confusion_metrics([x["label"] for x in sample],
                                          [int(x[det] >= thr) for x in sample])
                    rows.append({"detector": det, "threshold": round(thr, 9), "split": split,
                                 "method": f"LSB-{k}", "bpp": rate, "n_cover": len(cov), "n_stego": len(st),
                                 **{kk: fmt(v, 4) for kk, v in m.items()}})
    write_csv(rows, RESULTS / "e5_steganaliza.csv")

    # rozklady wynikow detektorow
    fig, axes = plt.subplots(2, 2, figsize=(14, 8))
    for i, det in enumerate(DETECTORS):
        for j, split in enumerate(("same_test", "shifted_test")):
            ax = axes[i, j]
            bins = np.linspace(min(x[det] for x in records), 1, 40)
            ax.hist([x[det] for x in records if x["split"] == split and x["label"] == 0], bins=bins,
                    alpha=0.5, color="#777", label="cover")
            for k, ls in ((1, "-"), (2, "--")):
                for rate, c in zip((0.1, 0.4, 0.8), ("#9ecae1", "#3182bd", "#08519c") if k == 1
                                   else ("#fcae91", "#fb6a4a", "#a50f15")):
                    ax.hist([x[det] for x in records if x["split"] == split and x["method"] == f"LSB-{k}"
                             and x["rate"] == rate], bins=bins, histtype="step", lw=1.6, ls=ls, color=c,
                            label=f"LSB-{k} {rate} bpp")
            ax.axvline(thresholds[det], color="k", lw=1, ls=":", label="próg")
            ax.set_title(f"{det} — {split}")
            ax.set_xlabel("score")
        axes[i, 0].set_ylabel("liczba obrazów")
    axes[0, 0].legend(fontsize=7, ncol=2)
    fig.suptitle("E5: rozkłady wskaźników detektorów (próg z coverów calibration, FPR ≤ 10%)")
    savefig(fig, "e5_rozklady.png")

    # TPR vs bpp
    fig, axes = plt.subplots(1, 2, figsize=(12, 4.2), sharey=True)
    for ax, split in zip(axes, ("same_test", "shifted_test")):
        for det, mk in (("pair_balance", "o"), ("quad_balance", "s")):
            for k in (1, 2):
                r = [x for x in rows if x["detector"] == det and x["split"] == split and x["method"] == f"LSB-{k}"]
                ax.plot([x["bpp"] for x in r], [x["TPR"] for x in r], mk + ("-" if k == 1 else "--"),
                        color=COLORS[k], alpha=1 if det == "pair_balance" else 0.55, label=f"{det}, LSB-{k}")
        fpr = next(x["FPR"] for x in rows if x["split"] == split)
        ax.set_title(f"{split} (FPR pair = {fpr})")
        ax.set_xlabel("ładunek [bpp]")
        ax.grid(alpha=0.3)
    axes[0].set_ylabel("TPR")
    axes[0].legend(fontsize=8)
    savefig(fig, "e5_tpr_vs_bpp.png")
    return rows


# ---------------------------------------------------------------- E6
def e6_robustness(images):
    print("E6: odpornosc na kanal")
    rows = []
    frame_bits = to_bits(pack_frame(MESSAGE))
    for name in ("obraz", "texture", "gradient"):
        img = images[name]
        for k in (1, 2):
            cap = capacity_bits(img.shape, k)
            rng = np.random.default_rng(SEED)
            payload = random_bits(cap // 2, rng)  # 50% pojemnosci danej metody
            stego_payload = embed_lsb_k(img, payload, k)
            stego_frame = embed_lsb_k(img, frame_bits, k)
            for ch_name, ch in CHANNELS.items():
                out = extract_lsb_k(ch(stego_payload), payload.size, k)
                row = {"image": name, "k": k, "channel": ch_name, "payload_bits": payload.size,
                       "ber": fmt(ber(payload, out), 5)}
                if k == 2:
                    row["ber_bit1"] = fmt(ber(payload[0::2], out[0::2]), 5)
                    row["ber_bit0"] = fmt(ber(payload[1::2], out[1::2]), 5)
                else:
                    row["ber_bit1"] = "-"
                    row["ber_bit0"] = row["ber"]
                try:
                    ok = read_frame(ch(stego_frame), extractor(k), cap) == MESSAGE
                    row["frame"] = "OK" if ok else "zla tresc"
                except ValueError as e:
                    row["frame"] = "blad: " + str(e).split(";")[0].split(":")[0]
                rows.append(row)
    write_csv(rows, RESULTS / "e6_odpornosc.csv")
    return rows


# ---------------------------------------------------------------- main
def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("which", nargs="*", default=["e1", "e2", "e3", "e4", "e5", "e6"])
    args = ap.parse_args()
    which = {w.lower() for w in args.which}
    images = load_all() if which - {"e5"} else {}
    if "e1" in which:
        e1_capacity(images)
    if "e2" in which:
        e2_quality(images)
    if "e3" in which:
        e3_visual(images)
    if "e4" in which:
        e4_histograms(images)
    if "e5" in which:
        e5_steganalysis()
    if "e6" in which:
        e6_robustness(images)


if __name__ == "__main__":
    main()
