# Miniprojekt — porównanie metody LSB-1 z metodą LSB-2

## 1. Temat i cel

Porównanie dwóch wariantów steganografii przez podmianę najmniej znaczących bitów w obrazach rastrowych:

- **LSB-1** — w każdej próbce (piksel w odcieniach szarości lub składowa RGB) podmieniany jest 1 najmłodszy bit: `x' = (x & 0b11111110) | b`,
- **LSB-2** — w każdej próbce podmieniane są 2 najmłodsze bity: `x' = (x & 0b11111100) | (b1 << 1 | b0)`.

Celem jest ilościowe pokazanie kompromisu **pojemność ↔ niewidoczność ↔ wykrywalność ↔ odporność** oraz odpowiedź na pytanie: *czy przy tym samym ładunku bardziej opłaca się użyć LSB-1 na większej liczbie próbek, czy LSB-2 na mniejszej?*

Projekt bazuje bezpośrednio na materiałach z laboratoriów:

| Lab | Co wykorzystujemy |
|---|---|
| Lab 1 (`lab1/`) | `embed_lsb`, `extract_lsb`, `mse_psnr`, `ber`, ramka `pack_frame`/`read_frame` z HMAC-SHA256 (`helpers.py`), eksperyment PNG vs JPEG (`zad_d.py`), obrazy `obraz.png`, `kwadrat*.png` |
| Lab 2 (`lab2_dct_project/`) | kanał `jpeg_roundtrip` (quality 95/75), schemat eksperymentu „parametr × kanał” zapisywany do CSV, obrazy `texture.png`, `edges.png`, `gradient.png`, stały `SEED=2026` |
| Lab 3 (`lab3/`) | detektor `pair_balance_score`, kalibracja progu tylko na coverach (`calibration`, FPR ≤ 10%), metryki TPR/FPR/accuracy, zbiór 128×128 L z podziałem `calibration / same_test / shifted_test` |

## 2. Pytania badawcze i hipotezy

1. **Pojemność.** LSB-2 ma dwukrotnie większą pojemność surową (`2·N` bitów zamiast `N`, gdzie `N` = liczba próbek). Pojemność użyteczna = pojemność surowa − 40 B narzutu ramki (magic + długość + HMAC).
2. **Jakość obrazu przy pełnym wypełnieniu.** Przy losowym ładunku oczekiwany błąd kwadratowy na próbkę:
   - LSB-1: `E[(x−x')²] = 0,5` → PSNR ≈ **51,1 dB**,
   - LSB-2: `E[(x−x')²] = 2,5` → PSNR ≈ **44,2 dB**.
   (dla LSB-2: dwie niezależne zmienne równomierne na {0,1,2,3}, `2·Var = 2·1,25`).
3. **Jakość przy tym samym ładunku `M` bitów.** LSB-1 zużywa `M` próbek, LSB-2 — `M/2` próbek. MSE: LSB-1 ≈ `0,5·M/N`, LSB-2 ≈ `1,25·M/N`. **Hipoteza H1:** przy równym ładunku LSB-2 daje ok. 4 dB niższy PSNR (`10·log10(2,5) ≈ 3,98 dB`), mimo że modyfikuje dwa razy mniej próbek.
4. **Maksymalne zniekształcenie.** LSB-1: |Δ| ≤ 1, LSB-2: |Δ| ≤ 3. **H2:** na obrazach gładkich (`gradient.png`, `kwadrat*.png`) LSB-2 da widoczne artefakty w płaskich obszarach, LSB-1 — nie.
5. **Wykrywalność.** **H3:** detektor `pair_balance_score` z Lab 3 wykrywa oba warianty; przy tej samej liczbie bitów na próbkę (bpp) LSB-2 wyrównuje pary (2i, 2i+1) słabiej na próbkę, ale dodatkowo wyrównuje czwórki (4i…4i+3) — sprawdzimy też rozszerzony wskaźnik „quad balance”.
6. **Odporność.** **H4:** oba warianty są kruche — po JPEG (q = 95 i 75) BER ≈ 0,5 i HMAC odrzuca ramkę; LSB-2 nie daje istotnej przewagi (drugi bit też jest niszczony przez kwantyzację DCT, co znamy z Lab 1 i Lab 2).

## 3. Dane

- `lab1/obraz.png` (RGB) — główny obraz demonstracyjny,
- `lab2_dct_project/data/texture.png`, `edges.png`, `gradient.png` — trzy typy treści (tekstura / krawędzie / gładki),
- `lab1/kwadrat0–3.png` — sztuczne obrazy płaskie (najgorszy przypadek dla widoczności),
- `lab3/data/images/` — 60 coverów 128×128 L (rodziny A i B, splity `calibration`, `same_test`, `shifted_test`); stego dla LSB-1 i LSB-2 generujemy **sami** z coverów, nie używamy gotowych plików stego z Lab 3 (nie wiadomo, jaką metodą powstały).

Ładunek: losowe bajty z `np.random.default_rng(2026)` (dla metryk) oraz rzeczywista wiadomość tekstowa UTF-8 opakowana w `pack_frame` (dla testu poprawności i HMAC).

## 4. Implementacja

Struktura katalogu `mini-projekt/`:

```
mini-projekt/
├── PLAN.md
├── README.md                 # jak uruchomić
├── requirements.txt          # numpy, pillow, matplotlib
├── src/
│   ├── lsb.py                # embed_lsb_k / extract_lsb_k (k ∈ {1, 2})
│   ├── metrics.py            # mse_psnr, ber, max_abs_diff, changed_samples
│   ├── channels.py           # bez_zmian, png_roundtrip, jpeg_roundtrip(q)
│   ├── steganalysis.py       # pair_balance_score, quad_balance_score, kalibracja progu
│   └── experiments.py        # E1–E6, zapis CSV i wykresów
├── tests/
│   └── test_contract.py      # testy kontraktowe (unittest)
└── results/
    ├── *.csv
    └── figures/*.png
```

### 4.1 Funkcje rdzeniowe (`src/lsb.py`)

- `embed_lsb_k(cover, bits, k)` — uogólnienie `embed_lsb` z Lab 1:
  - walidacja: `dtype == uint8`, `k ∈ {1, 2}`, bity ∈ {0,1}, `len(bits) ≤ k·cover.size`,
  - dopełnienie bitów zerami do wielokrotności `k`, grupowanie po `k` bitów (MSB-first w grupie),
  - `mask = 0xFF ^ ((1 << k) − 1)`, `flat[:n] = (flat[:n] & mask) | symbols`,
  - zwraca kopię — wejście nie może się zmienić.
- `extract_lsb_k(stego, nbits, k)` — odczyt `ceil(nbits/k)` próbek, rozpakowanie symboli na bity, obcięcie do `nbits`.
- `capacity_bits(shape, k)` i `capacity_payload_bytes(shape, k)` (z odjęciem `OVERHEAD = 40`).
- Adapter do `read_frame`: `lambda img, n: extract_lsb_k(img, n, k)` — ramka z HMAC z Lab 1 działa bez zmian dla obu wariantów.

### 4.2 Testy kontraktowe (`tests/test_contract.py`)

1. round-trip `embed → extract` daje BER = 0 dla k = 1 i k = 2 (także dla nieparzystej liczby bitów przy k = 2),
2. wejście nie jest modyfikowane,
3. `max |stego − cover| ≤ 2^k − 1`,
4. przekroczenie pojemności → `ValueError` (granica: `k·N` bitów przechodzi, `k·N + 1` nie),
5. ramka `pack_frame` → osadzenie → `read_frame` zwraca wiadomość; zmiana 1 bitu ładunku → błąd HMAC,
6. MSE = 0 → PSNR = ∞,
7. k = 1 daje wynik identyczny z `embed_lsb` z Lab 1 (test regresyjny).

## 5. Eksperymenty

Wszystkie wyniki do CSV (format jak `wyniki_lab2.csv`: jeden wiersz = jedna kombinacja parametrów), stałe ziarno 2026.

### E1 — Pojemność
Tabela dla każdego obrazu: `N` próbek, pojemność surowa [bit] i użyteczna [B] dla k = 1, 2.

### E2 — Jakość vs ładunek (główny eksperyment)
- Ładunek względny: 10%, 25%, 50%, 75%, 100% **pojemności LSB-1** (czyli 0,1–1,0 bpp); dla LSB-2 dodatkowo 125%–200% (1,25–2,0 bpp), czego LSB-1 nie zmieści.
- Metryki: MSE, PSNR, `max|Δ|`, liczba zmienionych próbek, BER (kontrolnie = 0).
- Porównanie wyników z wartościami teoretycznymi z p. 2 (kolumna `psnr_theory`).
- Wykres: PSNR [dB] vs ładunek [bpp], dwie krzywe + linia teorii, osobno dla każdego obrazu.

### E3 — Wizualizacja
- Obraz różnicowy `|stego − cover|` wzmocniony (×85 dla LSB-2, ×255 dla LSB-1) przy pełnym wypełnieniu,
- płaszczyzny bitowe 0 i 1 covera i stego (pokazuje, że LSB-2 „zaszumia” także bit 1),
- powiększenie fragmentu `gradient.png` / `kwadrat*.png` — ocena widoczności artefaktów (H2),
- opcjonalnie: SSIM (jeśli dostępny `scikit-image`) jako miara uzupełniająca PSNR.

### E4 — Histogram
Histogramy covera, stego LSB-1 i stego LSB-2 (pełne wypełnienie) dla `gradient.png` i `obraz.png`. Oczekiwane: LSB-1 wyrównuje pary (2i, 2i+1), LSB-2 — czwórki (4i … 4i+3) — „schodki” w histogramie.

### E5 — Steganaliza (rozszerzenie Lab 3)
- Dla każdego covera z `lab3/data` generujemy stego LSB-1 i LSB-2 przy **tej samej gęstości ładunku** 0,1 / 0,4 / 0,8 bpp (LSB-2 dodatkowo 1,6 bpp).
- Detektory:
  - `pair_balance_score` (z Lab 3),
  - `quad_balance_score = 1 − Σ_i Σ_{j∈4i..4i+3} |h[j] − mean(h[4i..4i+3])| / (1,5·N)` (nowy, ukierunkowany na LSB-2; mianownik 1,5·N to maksymalna możliwa suma odchyleń, więc wynik ∈ [0, 1]).
- Próg kalibrowany **wyłącznie** na coverach z `calibration` przy FPR ≤ 10% i zamrażany (zasada z Lab 3).
- Metryki na `same_test` i `shifted_test`: TP, TN, FP, FN, TPR, FPR, accuracy — tabela LSB-1 vs LSB-2 × detektor × bpp.
- Wykres: rozkłady wyników detektora (cover / LSB-1 / LSB-2) dla każdego splitu.
- Pytanie: czy przy tej samej liczbie *bitów* LSB-2 jest łatwiej, czy trudniej wykrywalny niż LSB-1?

### E6 — Odporność na kanał
- Kanały: bez zmian, zapis/odczyt PNG, JPEG q = 95, JPEG q = 75 (`jpeg_roundtrip` z Lab 2).
- Dla każdego: BER osobno dla bitu 0 i bitu 1 (LSB-2), łączny BER, czy `read_frame` zwrócił wiadomość czy błąd HMAC/nagłówka.
- Weryfikacja H4.

## 6. Kryteria porównania (podsumowanie w raporcie)

| Kryterium | Miara | Oczekiwany zwycięzca |
|---|---|---|
| Pojemność | bity / próbka | LSB-2 (2×) |
| Jakość przy pełnym wypełnieniu | PSNR, max\|Δ\| | LSB-1 (~7 dB lepiej) |
| Jakość przy równym ładunku | PSNR | LSB-1 (~4 dB lepiej) |
| Widoczność na gładkich obszarach | obraz różnicowy, zoom | LSB-1 |
| Wykrywalność | TPR przy FPR ≤ 10% | do zbadania (E5) |
| Odporność na JPEG | BER, HMAC | remis — obie kruche |
| Złożoność implementacji | — | remis |

## 7. Harmonogram

| Etap | Zakres | Czas |
|---|---|---|
| 1 | `lsb.py`, `metrics.py`, `channels.py` + testy kontraktowe zielone | 1 dzień |
| 2 | E1, E2 (+ wykresy PSNR vs bpp, porównanie z teorią) | 1 dzień |
| 3 | E3, E4 (wizualizacje, histogramy) | 0,5 dnia |
| 4 | E5 — steganaliza na danych Lab 3 | 1 dzień |
| 5 | E6 — kanały, HMAC | 0,5 dnia |
| 6 | Raport (`raport.md` → `.docx`), README, uporządkowanie wyników | 1 dzień |

## 8. Raport — szkic struktury

1. Wstęp i cel
2. Opis metod LSB-1 i LSB-2 (wzory, maski, pojemność, analiza teoretyczna MSE)
3. Dane i środowisko (wersje Pythona, NumPy, Pillow; ziarno)
4. Wyniki E1–E6 (tabele + wykresy)
5. Dyskusja: weryfikacja hipotez H1–H4, kompromis pojemność/jakość/wykrywalność
6. Wnioski i rekomendacja: kiedy LSB-2 ma sens (duży ładunek, obrazy teksturowane), kiedy lepszy jest LSB-1 (mały ładunek, obrazy gładkie, ryzyko steganalizy)
7. Ograniczenia: mały i syntetyczny zbiór, prosty detektor dydaktyczny (nie współczesny steganalizator), osadzanie sekwencyjne — bez losowej permutacji pozycji i bez LSB matching (±1)

## 9. Możliwe rozszerzenia (jeśli starczy czasu)

- Losowa kolejność próbek z kluczem (analogicznie do `watermark_positions` z `helpers.py`) i jej wpływ na detektor.
- LSB matching (±1) jako trzeci punkt odniesienia.
- Adaptacyjne LSB-2: 2 bity tylko w obszarach o dużej wariancji lokalnej, 1 bit w gładkich.
- Test chi-kwadrat Westfelda–Pfitzmanna jako drugi detektor.
