# Raport — porównanie LSB-1 i LSB-2

## 0. Checkpoint mini-projektu

| | |
|---|---|
| **Problem** | Jak liczba podmienianych najmłodszych bitów wpływa na kompromis pojemność ↔ jakość ↔ wykrywalność ↔ odporność? |
| **Metoda bazowa** | LSB-1: sekwencyjna podmiana 1 bitu na próbkę (`embed_lsb` z Lab 1) z ramką HMAC-SHA256 |
| **Jedna zmiana** | LSB-2: podmiana 2 najmłodszych bitów na próbkę (`x' = (x & 0xFC) \| s`) |
| **Kanał** | bez zmian, PNG, JPEG quality 95 i 75 (jak w Lab 1 i Lab 2) |
| **Metryka** | jakość: MSE, PSNR, SSIM, max\|Δ\|; poprawność: BER i weryfikacja HMAC; wykrywalność: TPR przy progu z FPR ≤ 10% (detektor z Lab 3) |

## 1. Cel

Ilościowe porównanie dwóch wariantów steganografii przez podmianę najmłodszych bitów: LSB-1 (1 bit na próbkę) i LSB-2 (2 bity na próbkę). Kryteria: pojemność, jakość obrazu, wykrywalność i odporność na kanał. Plan eksperymentów: [PLAN.md](PLAN.md).

## 2. Metody

| | LSB-1 | LSB-2 |
|---|---|---|
| Reguła | `x' = (x & 0xFE) \| b` | `x' = (x & 0xFC) \| (b₁b₀)₂` |
| Pojemność surowa | N bitów | 2·N bitów |
| max \|Δ\| | 1 | 3 |
| Oczekiwane MSE na zmodyfikowaną próbkę | 0,5 | 2,5 |
| MSE przy ładunku *r* bpp | 0,5·r | 1,25·r |

N to liczba próbek (pikseli w L, składowych w RGB). Teoria zakłada losowy ładunek i równomierny rozkład najmłodszych bitów covera. Osadzanie jest sekwencyjne, bez klucza. Ładunek użytkowy jest opakowany w ramkę z HMAC-SHA256 z Lab 1 (40 B narzutu).

## 3. Dane i odtwarzalność

- `lab1/obraz.png` (RGB 1448×1086), `lab1/kwadrat0–3.png` (RGB 1254×1254, 8–9 różnych wartości),
- `lab2_dct_project/data/texture.png`, `edges.png`, `gradient.png` (L 512×512),
- `lab3/data/images` — tylko 60 coverów 128×128 L. Stego dla obu metod wygenerowano z coverów, bez użycia gotowych plików stego z Lab 3.

Testy kontraktowe: **11/11 zaliczonych**. Sprawdzają m.in. round-trip z BER = 0, nienaruszalność wejścia, granicę pojemności, ramkę z HMAC, wykrycie zmiany 1 bitu i zgodność k = 1 z `lab1/lab1.py`. Ziarno losowania: `SEED=2026`.

## 4. Wyniki

### E1 — Pojemność ([e1_pojemnosc.csv](results/e1_pojemnosc.csv))

| Obraz | N | LSB-1 [B użytkowych] | LSB-2 [B użytkowych] |
|---|---:|---:|---:|
| obraz (RGB) | 4 717 584 | 589 658 | 1 179 356 |
| texture / edges / gradient (L 512²) | 262 144 | 32 728 | 65 496 |
| kwadrat0–3 (RGB) | 4 717 548 | 589 653 | 1 179 347 |

LSB-2 ma dokładnie dwukrotnie większą pojemność surową. Po odjęciu 40 B narzutu ramki pojemność użytkowa jest nieco ponad dwukrotnie większa.

### E2 — Jakość obrazu ([e2_jakosc.csv](results/e2_jakosc.csv), [e2_rowny_ladunek.csv](results/e2_rowny_ladunek.csv))

![PSNR vs bpp](results/figures/e2_psnr_vs_bpp.png)

**Pełne wypełnienie** (obraz `texture`):

| Metoda | bpp | MSE | PSNR [dB] | PSNR teoria [dB] | SSIM | max\|Δ\| |
|---|---:|---:|---:|---:|---:|---:|
| LSB-1 | 1,0 | 0,4992 | 51,148 | 51,141 | 0,99940 | 1 |
| LSB-2 | 2,0 | 2,4931 | 44,163 | 44,151 | 0,99701 | 3 |

**Równy ładunek** (różnica PSNR LSB-1 − LSB-2):

| Obraz | 0,1 bpp | 0,5 bpp | 1,0 bpp |
|---|---:|---:|---:|
| obraz | 3,98 dB | 3,95 dB | 3,96 dB |
| texture | 4,00 dB | 3,99 dB | 3,98 dB |
| gradient | 3,92 dB | 3,95 dB | 3,99 dB |
| edges | 4,10 dB | 3,77 dB | 3,71 dB |
| kwadrat0 | 2,72 dB | 3,06 dB | 3,04 dB |
| kwadrat3 | 4,79 dB | 5,06 dB | 5,07 dB |

Obserwacje:
- Dla obrazów o równomiernych niskich bitach (`obraz`, `texture`, `gradient`) pomiary zgadzają się z teorią do ±0,02 dB. Przewaga LSB-1 przy równym ładunku wynosi ≈ 3,98 dB (teoria: 10·log₁₀ 2,5 = 3,98 dB).
- Przy tym samym ładunku LSB-2 modyfikuje mniej próbek, np. dla `texture` przy 1 bpp: 98 217 zamiast 130 862. Mimo to ma wyższe MSE, bo każda zmiana jest większa.
- Na obrazach `kwadrat*`, które mają tylko kilka wartości, wynik dla LSB-2 zależy od rozkładu dwóch najmłodszych bitów covera. W `kwadrat0` dominuje reszta 1 (52%), co daje E[Δ²] = 1,93 i PSNR lepszy od teorii. W `kwadrat3` dominują reszty 0 i 3 (79% łącznie), co daje E[Δ²] = 3,08 i PSNR gorszy od teorii. Dla LSB-1 E[Δ²] = 0,5 niezależnie od covera, bo dla każdej wartości bitu prawdopodobieństwo zmiany wynosi ½.
- SSIM maleje w tym samym kierunku. Największy spadek jest na gładkim `gradient`: 0,9918 (LSB-1, 1 bpp) wobec 0,9646 (LSB-2, 2 bpp).

**H1 potwierdzona**: przy równym ładunku LSB-2 jest ≈ 4 dB gorszy. Przy pełnym wypełnieniu różnica wynosi ≈ 7 dB.

### E3 — Wizualizacja

![zoom gradient](results/figures/e3_zoom_gradient.png)

Na powiększonym fragmencie gradientu (rozciągnięty kontrast 128–147) LSB-1 zostawia regularne pasy z lekkim szumem ±1. LSB-2 zaciera granice pasów, bo szum ±3 jest szerszy niż jeden stopień gradientu. Pozostałe rysunki:
- obrazy różnicowe: [texture](results/figures/e3_roznica_texture.png), [gradient](results/figures/e3_roznica_gradient.png), [obraz](results/figures/e3_roznica_obraz.png), [kwadrat0](results/figures/e3_roznica_kwadrat0.png);
- płaszczyzny bitowe: [texture](results/figures/e3_plaszczyzny_texture.png), [gradient](results/figures/e3_plaszczyzny_gradient.png). LSB-2 zamienia w szum także płaszczyznę bitu 1, która w coverze gradientu ma wyraźną strukturę.

Bez rozciągania kontrastu zmiana o ±3 na skali 0–255 to ok. 1% zakresu, więc na typowym monitorze nie powinna być widoczna. Nie przeprowadzono jednak testu percepcyjnego. **H2 potwierdzona częściowo**: artefakty LSB-2 na gładkich obszarach są wyraźnie silniejsze, ale w tym eksperymencie widać je dopiero po rozciągnięciu kontrastu.

### E4 — Histogram

![histogram kwadrat0](results/figures/e4_histogram_kwadrat0.png)

Cover `kwadrat0` ma nierówne słupki 176–179. LSB-1 wyrównuje pary (176, 177) i (178, 179), ale pary nadal różnią się między sobą. LSB-2 wyrównuje całą czwórkę 176–179 do czterech równych słupków. Ten sam efekt widać na [edges](results/figures/e4_histogram_edges.png): cover ma tylko wartości parzyste, a LSB-2 rozkłada je na całe czwórki. Na [obraz](results/figures/e4_histogram_obraz.png) efekt jest słabszy, bo histogram covera jest już dość gładki.

### E5 — Steganaliza ([e5_steganaliza.csv](results/e5_steganaliza.csv))

Progi zostały wyznaczone tylko na 20 coverach z `calibration` (FPR = 0,10) i zamrożone: `pair_balance` ≥ 0,640869, `quad_balance` ≥ 0,759216.

**same_test** (20 cover + 20 stego, FPR = 0,15 dla obu detektorów):

| bpp | TPR LSB-1 | TPR LSB-2 | zmodyfikowane próbki LSB-1 / LSB-2 |
|---:|---:|---:|---:|
| 0,1 | 0,25 | 0,15 | 10% / 5% |
| 0,4 | 0,60 | 0,30 | 40% / 20% |
| 0,8 | 1,00 | 0,60 | 80% / 40% |
| 1,6 | — | 1,00 | — / 80% |

![rozkłady](results/figures/e5_rozklady.png)

Obserwacje:
- **Przy tej samej liczbie bitów LSB-2 jest trudniej wykrywalny dla obu detektorów histogramowych.** Tam, gdzie da się to porównać, TPR LSB-2 przy *r* bpp jest dokładnie równy TPR LSB-1 przy *r*/2 bpp: 0,8 ↔ 0,4 daje 0,60 dla obu, a 1,6 ↔ 0,8 daje 1,00 dla obu. Detektor reaguje więc na odsetek zmodyfikowanych próbek, a nie na liczbę osadzonych bitów. LSB-2 przy tym samym ładunku zmienia o połowę mniej próbek.
- `quad_balance` dał na tym zbiorze dokładnie te same decyzje co `pair_balance`. Przy osadzaniu sekwencyjnym oba wskaźniki mierzą w praktyce to samo: odsetek próbek z losowymi niskimi bitami. Nie poprawiają wykrywania LSB-2.
- **shifted_test**: wszystkie covery rodziny B przekraczają próg obu detektorów (FPR = 1,00, accuracy = 0,50). Detektor skalibrowany na rodzinie A nie przenosi się na inne źródło. To ten sam problem przesunięcia domeny co w Lab 3 i dotyczy obu metod jednakowo.

**H3**: oba warianty są wykrywane. Kierunek różnicy jest odwrotny niż w intuicji „więcej bitów = łatwiej wykryć”: przy równym ładunku LSB-2 wypada lepiej, przy równej liczbie zmodyfikowanych próbek obie metody są równoważne.

### E6 — Odporność na kanał ([e6_odpornosc.csv](results/e6_odpornosc.csv))

Ładunek losowy zajmował 50% pojemności danej metody. Osobno osadzano ramkę z wiadomością UTF-8 i HMAC.

| Obraz | Metoda | bez zmian | PNG | JPEG 95 | JPEG 75 | Ramka po JPEG |
|---|---|---:|---:|---:|---:|---|
| obraz | LSB-1 | 0 | 0 | 0,500 | 0,500 | błąd nagłówka |
| obraz | LSB-2 | 0 | 0 | 0,497 | 0,500 | błąd nagłówka |
| texture | LSB-1 | 0 | 0 | 0,503 | 0,498 | błąd nagłówka |
| texture | LSB-2 | 0 | 0 | 0,496 | 0,501 | błąd nagłówka |
| gradient | LSB-1 | 0 | 0 | 0,398 | 0,490 | błąd nagłówka |
| gradient | LSB-2 | 0 | 0 | 0,418 | 0,485 | błąd nagłówka |

- Kanały bezstratne (bez zmian, PNG): BER = 0 i poprawny odczyt ramki dla obu metod.
- Po JPEG BER ≈ 0,5, czyli odczyt jest losowy, a ramka jest odrzucana już na nagłówku (magic `STG1`).
- Jedyny ślad informacji: na gładkim `gradient` przy JPEG 95 bit 1 w LSB-2 ma BER 0,33, a bit 0 — 0,50. Starszy bit przetrwa częściej, ale to za mało, żeby odzyskać wiadomość.

**H4 potwierdzona**: obie metody są kruche wobec JPEG. LSB-2 nie daje praktycznej przewagi.

## 5. Podsumowanie

| Kryterium | Wynik | Lepsza metoda |
|---|---|---|
| Pojemność | 2·N vs N bitów | LSB-2 |
| Jakość przy pełnym wypełnieniu | 51,1 vs 44,2 dB | LSB-1 (+7 dB) |
| Jakość przy równym ładunku | ≈ 4 dB różnicy (2,7–5,1 dB na obrazach syntetycznych) | LSB-1 |
| Widoczność na gładkich obszarach | szum ±3 zaciera stopnie gradientu | LSB-1 |
| Wykrywalność histogramowa przy równym ładunku | TPR LSB-2(r) = TPR LSB-1(r/2) | LSB-2 |
| Odporność na JPEG | BER ≈ 0,5 dla obu | remis |

## 6. Wnioski

1. LSB-2 podwaja pojemność kosztem ≈ 7 dB PSNR przy pełnym wypełnieniu.
2. Przy tym samym ładunku LSB-1 daje lepszą jakość (≈ 4 dB), a LSB-2 rzadziej uruchamia detektory histogramowe, bo zmienia o połowę mniej próbek. Wybór zależy od priorytetu: niewidoczność dla człowieka (LSB-1) czy prosta steganaliza statystyczna (LSB-2).
3. Na obrazach gładkich i syntetycznych LSB-2 jest ryzykowny: szum ±3 jest porównywalny z lokalnymi stopniami jasności, a wynik silnie zależy od rozkładu niskich bitów covera (rozrzut 2,7–5,1 dB).
4. Żadna z metod nie nadaje się do kanałów z kompresją stratną. Do tego potrzebne są metody w dziedzinie transformaty, jak DCT z Lab 2.

## 7. Ograniczenia

- Mały zbiór (8 obrazów do jakości, 60 coverów 128×128 do steganalizy), częściowo syntetyczny.
- Detektory są dydaktyczne. Silniejszy steganalizator, np. RS, SPA albo uczony, może inaczej rozróżniać LSB-1 i LSB-2.
- Osadzanie sekwencyjne bez klucza i bez permutacji pozycji. Nie badano LSB matching (±1).
- SSIM jest uproszczony (okno jednorodne 7×7), więc służy tylko do porównań względnych.
