# 🌦️ Weather Forecast Tutor (Synoptic Map Drawing Trainer)

**▶ Live app: https://cyamanlar.github.io/synoptic-map-drawing-trainer/web/** (no install, runs in the browser)

A step-by-step tutor for hand analysis of weather charts, built for synoptic meteorology courses
(İTÜ MTO302E / MTO344E). It generates realistic station maps, lets you draw the analysis, **finds your
mistakes and explains how to fix them**, and prints worksheets with answer keys for practice
**with pencil on paper**, as in the exam.

| Worksheet (what you get) | Answer key (what you check against) |
|---|---|
| ![worksheet](figures/worksheet_500.png) | ![answer](figures/answer_500.png) |

## What is in the browser app (`web/index.html`)

| Tab | What you do |
|---|---|
| 1 · Learn | Tip cards: surface-chart drawing order, weather ahead of/behind cold and warm fronts, convergence/divergence, air masses, troughs/ridges, cut-off lows, omega blocks, advection, jet, isopleth rules, Turkish snow/frost/gale thresholds (MGM) |
| 2 · Station model | Decode pressure code, wind barb, T, Td, cloud cover and tendency; instant feedback |
| 3 · Interpolation | Click where a line crosses between two stations; shows the calculation |
| 4 · Map workshop | Surface, 850, 700, 500 and 300 hPa charts, each with its own tips. Tools: isobar/contour, isotherm (auto course colours), free pen (colour, solid/dashed/dotted), cold/warm/occluded/stationary fronts with symbols, trough, ridge, jet axis, H/L, CAA/WAA, jet core. Step-by-step guide per chart, hint layers, numbered mistakes on the map (wrong value, crossing lines, lines ending inside the map, front too far back/ahead, symbols on the wrong side, missed H/L, wrong advection sign…). Upload your own blank map to draw on it. |
| 5 · Quiz | 43 multiple-choice questions with explanations, by topic |
| 6 · Glossary | Abbreviations and terms with definitions and Turkish equivalents |

The surface charts contain a synthetic frontal cyclone (open wave, occluded, or long cold front) with
consistent pressure kinks, temperature contrast, wind shift, pressure tendency, cloud and present
weather, so fronts can be located from the station data exactly as on a real chart.

## Machine Learning perspective

Drawing a chart by hand is a chain of ML problems: isobars/contours = **spatial regression**,
H/L centres = **peak/object detection**, fronts = **semantic segmentation** (U-Net), trough/ridge and
blocking = **image classification/segmentation**, the app's scoring = an **evaluation metric**.
`ml/objective_analysis_benchmark.py` reconstructs the field from the station plot with classic
objective analysis (Cressman, Barnes) and ML (thin-plate splines, Gaussian Process regression = kriging):

| RMSE (hPa / gpdm) | nearest | Cressman | Barnes | thin-plate spline | Gaussian Process |
|---|---|---|---|---|---|
| surface | 2.03 | 1.07 | 0.81 | 0.27 | **0.19** |
| 500 hPa | 2.04 | 1.08 | 0.89 | 0.44 | **0.34** |

The Gaussian Process learns the correlation length and noise from the data and also returns an
uncertainty map. → algorithms, U-Net front-detection plan, skills and references: [`ml/README.md`](ml/README.md)

## Conventions built in

| Chart | Lines | Base | Interval | Analysis |
|---|---|---|---|---|
| Surface | isobars (hPa) | 1000 | 4 | H / L centres |
| 850 hPa | contours (gpdm) | 150 | 3 | **advection** (shaded in the answer: red warm, blue cold) |
| 700 hPa | contours (gpdm) | 300 | 6 | ridge & trough |
| 500 hPa | contours (gpdm) | 552 | 6 | ridge & trough |
| 300 hPa | contours (gpdm) | 900 | 6 | **jet stream** (isotachs from 60 kt every 20 kt) |
| Upper levels | isotherms (°C) | 0 | 2.5 | 0 & −20 blue · −25 green · −30 yellow · −35 brown · −40 black |

Station model: value (height in gpdm, or coded pressure at the surface: `124` = 1012.4 hPa) upper-right,
temperature upper-left, wind barb from the station circle.

## Install

```bash
pip install -r requirements.txt
pip install cartopy        # optional: coastlines and borders
```

## Use

**1. Practise on screen**
```bash
python draw.py practice --level 500 --scenario cutoff
```
Left-drag to draw a line – or, on a touchpad, click points along the line and press Enter (or double-click) to finish. Right-click deletes the last line. Keys:
`t` contour ↔ isotherm mode · `c` check (score) · `a` show/hide answer · `u` undo · `x` clear · `n` new map · `w` save picture · `q` quit.

![practice](figures/practice_screen.png)

Scoring: each line is matched to the nearest valid level (e.g. 558 gpdm) and the mean deviation of the true field
along your line is measured: **good** < ¼ interval, **ok** < ½ interval, otherwise **poor**. Levels you have not drawn are listed.

**2. Print worksheets (draw by hand)**
```bash
python draw.py print --n 2 --out worksheets.pdf                    # all five levels, twice
python draw.py print --levels 850 500 --scenario cutoff --interleave
```
Worksheets come first and answer keys at the end (or each answer right after its worksheet with `--interleave`).

**3. Use your own station values** (e.g. typed from a homework map)
```bash
python draw.py csv examples/stations_850_example.csv --level 850              # answer image
python draw.py csv examples/stations_850_example.csv --level 850 --practice   # draw on it
```
CSV columns: `lon,lat,value[,temp,wdir,wspd_kt]`.

Scenarios: `trough_ridge`, `cutoff` (cut-off low, as in the İzmir May-2026 snow case), `cyclone`, `blocking`.
Every map is reproducible with `--seed`.

## How the maps are made
Fields are synthetic but physically consistent: a westerly jet near 45°N with a planetary wave, optional cut-off low or
block; temperature cold in troughs and shifted against the height wave so there is warm and cold advection; winds are
geostrophic (surface winds turned 20° towards low pressure). See `trainer/fields.py`.

## Rules of thumb while drawing
- Lines never cross or end inside the map; they close around H/L centres or leave at the edge.
- Wind blows almost parallel to upper-level contours, low pressure on the left (Northern Hemisphere).
- Closer contours = stronger wind; draw isotachs denser on the cold (north) side of the jet.
- Interpolate linearly between stations: a 552 line passes about one third of the way from 550 to 556.
- 850 hPa: wind blowing across isotherms from cold to warm = cold advection.

## Türkçe kısa kılavuz
Bu program sinoptik harita analizini çalışmak için: istasyon değerleri olan bir harita üretir, sen fareyle izobar/kontur ve
izotermleri çizersin, `c` tuşu puanlar, `a` tuşu doğru analizi gösterir. `python draw.py print` ile elle çizmek için
yazdırılabilir alıştırma sayfaları ve cevap anahtarı üretilir. Kurallar dersin ödevindeki gibidir: yer 1000 hPa tabanlı
4 hPa; 850 hPa 150/3 gpdm; 700 hPa 300/6; 500 hPa 552/6; 300 hPa 900/6; izotermler 2,5 °C ve zorunlu renklerle.

## Author
**Cansu Yamanlar** – [GitHub](https://github.com/cyamanlar) · related case study: [May snow in İzmir 2026](https://github.com/cyamanlar/izmir-may-snow-2026)
