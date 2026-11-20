# 🗺️ Synoptic Map Drawing Trainer

Practise hand analysis of weather charts – isobars, height contours and isotherms – with the
conventions used in synoptic meteorology courses (İTÜ MTO302E). The app makes a realistic station
map, you draw the lines, and it **scores your analysis and shows the correct answer**.
It also prints worksheets with answer keys, so you can practise **with pencil on paper** exactly as in the exam.

| Worksheet (what you get) | Answer key (what you check against) |
|---|---|
| ![worksheet](figures/worksheet_500.png) | ![answer](figures/answer_500.png) |

## ▶️ Browser version (no install – recommended)
Open **`web/index.html`** in Chrome / Edge, or use the live page on GitHub Pages
(`https://cyamanlar.github.io/synoptic-map-drawing-trainer/web/` after enabling Pages).
Drag to draw, or – on a touchpad – click points along the line and press **Çizgiyi bitir** / Enter.
Buttons: new map, contour/isotherm mode, check (score), show answer, print worksheet / answer key.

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
