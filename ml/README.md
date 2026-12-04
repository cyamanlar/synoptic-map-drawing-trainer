# Machine Learning Perspective – Weather Forecast Tutor

Hand analysis of a weather chart is a chain of machine-learning problems. A forecaster who
draws isobars, finds H/L centres and places fronts is doing — by eye and experience — what
the models below learn from data.

## 1. The ML tasks hidden in a map-analysis assignment

| Analysis step (as in the app) | ML task | Input X → output y | Algorithms, simplest → most advanced |
|---|---|---|---|
| Isobars / height contours from station values | **Spatial regression (interpolation)** | (lon, lat, value) at stations → continuous field on a grid | nearest neighbour → Cressman / Barnes objective analysis [1, 2] → radial basis functions / thin-plate splines → **Gaussian Process regression = kriging** [3] |
| Isotherms | same, second variable | (lon, lat, T) → T field | same as above; multi-output GP / co-kriging if T and height are fitted together |
| H / L centres | **Peak (extremum) detection / object detection** | field → list of centres | local min/max filter → clustering of candidates → CNN object detector |
| Fronts (cold, warm, occluded, stationary) | **Semantic segmentation** (per-pixel classification) | T, Td, θw, wind, MSLP grids → class per pixel | thermal front parameter threshold [4] → Random Forest on pixel features → **U-Net CNN** [5, 6, 7, 8] |
| Trough / ridge axes, cut-off lows, omega blocks | segmentation / image classification | 500 hPa height (+ vorticity) → axes / "block yes-no" | curvature rules → CNN classifier → U-Net |
| 850 hPa advection | physics-derived feature | wind + T → −**V**·∇T | computed, not learned; becomes an input feature for other models |
| Jet axis and core | regression + peak detection | u, v → speed field, core | physics + peak detection; isotach segmentation with a CNN |
| Scoring your drawing (the "Check" button) | **evaluation metric** | your line vs truth | mean absolute deviation, share within tolerance, distance to true front (IoU / distance-tolerant CSI in the literature [5]) |

## 2. Experiment in this repo: classic objective analysis vs ML

`objective_analysis_benchmark.py` reconstructs the full field from the station plot on
synthetic maps (where the truth is known) with five methods and reports the RMSE on interior
grid points.

```bash
pip install scikit-learn scipy
python ml/objective_analysis_benchmark.py --n 10 --plot
```

Result (6 maps per level, RMSE in hPa / gpdm, lower is better):

| level | nearest | Cressman | Barnes | thin-plate spline | **Gaussian Process** |
|---|---|---|---|---|---|
| surface | 2.03 | 1.07 | 0.81 | 0.27 | **0.19** |
| 850 hPa | 0.88 | 0.44 | 0.52 | 0.41 | **0.37** |
| 500 hPa | 2.04 | 1.08 | 0.89 | 0.44 | **0.34** |
| 300 hPa | 3.09 | 1.65 | 1.26 | 0.48 | **0.36** |

![GP analysis](results/gpr_analysis_500.png)

Why the Gaussian Process wins: it **learns** the correlation length and the observation noise
from the data (marginal likelihood), instead of using a fixed radius as Cressman/Barnes do,
and it returns an **uncertainty map** (right panel) — largest where there are no stations,
exactly where a human analyst should draw lightly.

## 3. Front detection with a U-Net (next step)

* **Data:** ERA5 [9] fields (T, q, θw, u, v, MSLP at 1000/850 hPa) on a 0.25° grid; labels from
  operational front analyses (e.g. DWD surface analyses) rasterised to a 3-pixel-wide mask per
  front type, or from an objective method (thermal front parameter) for a first model [4, 8].
* **Model:** U-Net [10] encoder–decoder, 5 output classes (none, cold, warm, occluded,
  stationary); weighted cross-entropy or Dice loss because front pixels are rare.
* **Split:** by time (e.g. 2000–2016 train, 2017–2019 validation, 2020+ test) — random splits leak
  information because consecutive maps are nearly identical.
* **Metrics:** distance-tolerant POD / FAR / CSI (a predicted front within 100–250 km counts as a
  hit) [5]; IoU per class.
* **Interpretability:** saliency / layer-wise relevance — does the network look at the
  temperature gradient and wind shift, as a forecaster would? [11, 12]

## 4. What to learn from this project as an ML engineer

1. Spatial statistics: kriging/Gaussian Processes, kernels, hyper-parameter learning, uncertainty.
2. Classic objective analysis (Cressman, Barnes, optimal interpolation) — the ancestors of data assimilation.
3. CNNs and U-Net for segmentation; class imbalance (Dice/focal loss).
4. Geospatial data handling: xarray, netCDF/GRIB, regridding, map projections.
5. Leakage-free validation in space and time; meteorological verification scores.
6. Turning domain rules (isopleths never cross, fronts on the warm edge of the gradient) into
   features, constraints or tests — the advantage a meteorologist brings to ML.

## References

1. Cressman, G. P. (1959). An operational objective analysis system. *Monthly Weather Review*, 87(10), 367–374.
2. Barnes, S. L. (1964). A technique for maximizing details in numerical weather map analysis. *Journal of Applied Meteorology*, 3, 396–409.
3. Rasmussen, C. E., Williams, C. K. I. (2006). *Gaussian Processes for Machine Learning*. MIT Press. http://gaussianprocess.org/gpml/
4. Hewson, T. D. (1998). Objective fronts. *Meteorological Applications*, 5, 37–65.
5. Lagerquist, R., McGovern, A., Gagne, D. J. (2019). Deep learning for spatially explicit prediction of synoptic-scale fronts. *Weather and Forecasting*, 34(4). doi:10.1175/WAF-D-18-0183.1
6. Biard, J. C., Kunkel, K. E. (2019). Automated detection of weather fronts using a deep learning neural network. *Advances in Statistical Climatology, Meteorology and Oceanography*, 5, 147–160. doi:10.5194/ascmo-5-147-2019
7. Niebler, S., et al. (2022). Automated detection and classification of synoptic-scale fronts from atmospheric data grids. *Weather and Climate Dynamics*, 3, 113–137. doi:10.5194/wcd-3-113-2022
8. Wilks, D. S. (2019). *Statistical Methods in the Atmospheric Sciences* (4th ed.). Elsevier.
9. Hersbach, H., et al. (2020). The ERA5 global reanalysis. *QJRMS*, 146, 1999–2049. doi:10.1002/qj.3803
10. Ronneberger, O., Fischer, P., Brox, T. (2015). U-Net: Convolutional networks for biomedical image segmentation. *MICCAI*. arXiv:1505.04597
11. McGovern, A., et al. (2019). Making the black box more transparent. *BAMS*, 100(11), 2175–2199. doi:10.1175/BAMS-D-18-0195.1
12. Haupt, S. E., et al. (2022). The history and practice of AI in the environmental sciences. *BAMS*, 103(5), E1351–E1370. doi:10.1175/BAMS-D-20-0234.1
