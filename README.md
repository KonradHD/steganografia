# Miniprojekt — LSB-1 vs LSB-2

Porównanie steganografii LSB z podmianą 1 i 2 najmłodszych bitów. Plan: [PLAN.md](PLAN.md), wyniki i wnioski: [raport.md](raport.md).

## Zawartość

- `src/lsb.py` — `embed_lsb_k`, `extract_lsb_k` (k ∈ {1, 2}), pojemność, adapter `extractor(k)` do ramki.
- `src/framing.py` — ramka z HMAC-SHA256 z Lab 1 (`read_frame` przyjmuje pojemność w bitach, bo dla LSB-2 wynosi 2·N).
- `src/metrics.py` — MSE/PSNR, BER, max|Δ|, uproszczony SSIM, wartości teoretyczne MSE/PSNR.
- `src/channels.py` — kanały: bez zmian, PNG, JPEG 95, JPEG 75.
- `src/steganalysis.py` — `pair_balance_score` (Lab 3), `quad_balance_score` (nowy), kalibracja progu.
- `src/experiments.py` — eksperymenty E1–E6.
- `tests/test_contract.py` — 11 testów kontraktowych (w tym zgodność k=1 z `lab1/lab1.py`).
- `results/` — pliki CSV i wykresy (`results/figures/`).

Dane są czytane bezpośrednio z katalogów laboratoriów (`../lab1`, `../lab2_dct_project/data`, `../lab3/data`), więc folder `mini-projekt` musi leżeć obok nich.

## Uruchomienie (Windows PowerShell, z katalogu `mini-projekt`)

```powershell
python -m pip install -r requirements.txt
```

```powershell
python -m unittest discover -s tests -v
```

```powershell
python -m src.experiments
```

Wybrane eksperymenty: `python -m src.experiments e2 e5`. Pełny przebieg trwa ok. 1 minuty. Wszystkie losowania używają `SEED=2026`, więc wyniki są powtarzalne.

Środowisko użyte do wygenerowania wyników: Python 3.14.7, NumPy 2.5.4, SciPy 1.18.1, Pillow 13.0.0, Matplotlib 3.11.2.
