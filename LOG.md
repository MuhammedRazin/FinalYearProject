# Project Log

Format: date | who | what was done | settings / file names | notes

| Date       | Who    | What                                                                  | Settings / files                                                                                                                                                                                                                                                                                                                                                                              | Notes                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                          |
| ---------- | ------ | --------------------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| [date]     | [name] | Repo created (Stage 0)                                                | Folders: gee, data, notebooks, src, dashboard, report, results                                                                                                                                                                                                                                                                                                                                |                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                |
| 2026-10-29 | [name] | GEE access set up                                                     | Cloud project `crop-stress-kannur`; Earth Engine API enabled                                                                                                                                                                                                                                                                                                                                  | Needed to enable the API before exports would run                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                              |
| 2026-10-29 | [name] | Exported fixed cropland points                                        | `gee/01_export_points.js`; ESA WorldCover class 40, `stratifiedSample`, scale 100 m, seed 42; Asset `kannur_points`                                                                                                                                                                                                                                                                           | First version used `sample()` and gave only 35 points. Fixed with `stratifiedSample`. 1,721 points                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                             |
| 2026-10-29 | [name] | Exported monthly data, 2019-2025                                      | `gee/02_export_monthly.js`; Sentinel-2 L2A (B3, B4, B8, B11) with SCL cloud mask and monthly median; CHIRPS rain; ERA5-Land soil moisture; Sentinel-1 VV/VH; sampled at 20 m; missing = -9999; Drive folder `crop_stress_gee`                                                                                                                                                                 | Task failed on a band-type mismatch; fixed with `.toFloat()` in `maskS2`. Result: 7 CSVs, 144,564 rows (1,721 points x 84 months)                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                              |
| 2026-10-29 | [name] | Data-quality report                                                   | `src/02_data_quality.py`; `results/tables/data_quality_report.txt`; `results/figures/coverage_heatmap.png`                                                                                                                                                                                                                                                                                    | 13.1% of optical rows missing. Empty months: 2022-08, 2024-07, 2025-08. Under 50% valid: 2023-08, 2023-09, 2024-06, 2025-06, 2025-07. No point valid in fewer than 76% of months                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                               |
| 2026-10-29 | [name] | Missing-value diagnostics                                             | `src/check_missing.py`                                                                                                                                                                                                                                                                                                                                                                        | 19 points have no ERA5-Land soil moisture in any month. Radar missing for 4 whole months: 2019-04, 2020-02, 2023-03, 2023-12                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                   |
| 2026-10-30 | [name] | Gap handling                                                          | `src/03_gap_handling.py`; `FILL_METHOD = "clim"`; final climatology from years <= 2023; output `data/processed/monthly_filled.csv`                                                                                                                                                                                                                                                            | Fill methods compared by hiding known NDMI values (climatology from <= 2021, scored on 2022-2023). Climatology beat last-observation and anomaly fills in 5 of 6 cases                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                         |
| 2026-10-30 | [name] | Verified Stage 3                                                      | `src/verify_stage3.py`                                                                                                                                                                                                                                                                                                                                                                        | All checks passed: 5 extreme-reflectance rows cleared, 6,884 radar rows filled, no NaN in filled columns, real observations unchanged                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                          |
| 2026-10-31 | [name] | Feature table (Stage 4)                                               | `src/04_features.py`; output `data/processed/features.csv` (~93 MB), `data/processed/feature_list.json`; 38 features (current month + lags 1-3 for NDMI/NDVI/NDWI/rain/soil/VV/VH + rain sums + NDMI diff + month sin/cos); target = real NDMI at t+1; splits: train <= 2023, val = 2024, test = 2025; spatial hold-out = 20% of 0.1 degree blocks (224 points, about 13% of points, seed 42) | All 7 checks passed (5 leakage/alignment checks + 2 split checks). Scorable rows (target_valid = 1, all points): train 91,366, val 16,908, test 15,606. Summary in `results/tables/feature_table_summary.csv`                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                  |
| 2026-10-31 | [name] | Model training, first run (Stage 5)                                   | `src/05_train.py` (original version); Ridge, Random Forest (n=300), XGBoost (n=500, lr=0.05); scored on scorable val rows (target_valid=1, spatial_holdout=0, 14,792 rows)                                                                                                                                                                                                                    | **Superseded.** Training filter did not exclude the hold-out points (86,203 train rows, all 1,721 points). See the 2026-11-03 correction. Results were almost identical to the rerun                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                           |
| 2026-11-03 | [name] | Correction: hold-out excluded from training, Stage 5 rerun            | `src/05_train.py` (patched): train = split_time "train" AND spatial_holdout 0; class baselines added; confusion matrix plots the classifier with the higher weighted F1; old tables moved to `results/tables/old_run/`                                                                                                                                                                        | 74,948 train rows from 1,497 points. Validation scores essentially unchanged. RF RMSE 0.0860 (-7.8% vs climatology), R2 0.797. RF accuracy 0.784 vs seasonal-naive 0.762 and climatology 0.754. Details below                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                  |
| 2026-11-03 | [name] | Pre-Stage-6 consistency checks                                        | `src/pre_stage6_checks.py`; `results/tables/pre_stage6_checks.txt`                                                                                                                                                                                                                                                                                                                            | All checks passed: fill method is climatology in both the setting and the data; raw -> filled -> features -> models are in order; model and feature list agree (38). Hold-out = 224 points but only 5 blocks. Thin test months: 2025-07 (344 scorable rows), 2025-08 (0), 2024-07 (0). Class mix stable across splits (Low 0.40-0.43)                                                                                                                                                                                                                                                                                                                                                                                                          |
| 2026-11-03 | [name] | Stage 6 first full evaluation (validation AND 2025 test scored)       | `src/06_evaluate.py` with `EVALUATE_TEST = True`; `results/tables/stage6_*.csv`; report in `results/tables/stage6_report.txt`                                                                                                                                                                                                                                                                 | The script default was True, so the test sets were scored in the first run. RF beat climatology by 7.8% RMSE in 2024 but not in 2025 (-1.4% seen points, +2.1% unseen). 2025 accuracy is below the seasonal baselines. Details in the Stage 6 section. Do not tune on the test set from here                                                                                                                                                                                                                                                                                                                                                                                                                                                   |
| 2026-11-03 | [name] | Stage 7: rolling-origin evaluation and two diagnostics                | `src/07_rolling_origin.py`; folds 2021-2025, train on earlier years, climatology recomputed per fold; `results/tables/stage7_*.csv`, `results/figures/stage7_*.png`; report in `results/tables/stage7_report.txt`                                                                                                                                                                             | RF gain vs climatology by test year: +24.5, +21.2, +12.1, +7.8, -4.8 (%). RF RMSE stays about 0.086-0.098 while climatology improves from 0.124 to 0.093 as history grows. Oracle with next-month rain adds little. Rain-anomaly hypothesis not supported. Blend with climatology is better than climatology in 2023-2025 (exploratory)                                                                                                                                                                                                                                                                                                                                                                                                        |
| 2026-11-03 | [name] | Stage 8: equal-history comparison                                     | `src/08_equal_history.py`; random forest and climatology given the same 1, 2, 3, 4, 5 or all years of history for each test year 2021-2025; `results/tables/stage8_*.csv`, `results/figures/stage8_history_curve.png`; report in `results/tables/stage8_report.txt`                                                                                                                           | Integrity check against Stage 7 passed (RMSE difference 0.00004). Pooled 2024-2025: RF gain vs climatology +11.5% (1 yr), +14.0% (2 yrs), +2.6% (3), +0.4% (4), -0.9% (5), +1.9% (all), all month-level intervals include zero. RF with 1-2 years is about equal to climatology with all years (+1.7%, +3.5%, intervals include zero). 2025 flips from +13.6% to -10.0% when 2022 enters the training window. Blend is positive in all 24 cells                                                                                                                                                                                                                                                                                                |
| 2026-11-04 | [name] | Supervisor summary sent                                               | Doc "Crop Stress Forecasting: Progress Summary for Supervisor"                                                                                                                                                                                                                                                                                                                                | Supervisor replied that the group may go ahead with whatever it thinks is good (method choices left to the group). Proposed decisions recorded under Decisions                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                 |
| 2026-11-04 | [name] | Reference export (ERA5-Land, SMAP L4 v008), first version, and checks | `gee/03_export_reference.js` (scale 10000); `src/check_reference.py`, `src/check_reference_2.py`                                                                                                                                                                                                                                                                                              | 206,520 rows (1,721 points x 12 months x 2016-2025); values plausible. ERA5-Land missing for 93 points, but the earlier satellite export had 19 and only 9 overlap, so the 10 km sampling picked different pixels (14% of rows differ from the earlier export, correlation 0.928). Points fall into about 26 ERA5-Land and 27 SMAP pixels. ERA5-Land vs SMAP monthly anomaly correlation: 0.59 (surface), 0.71 (root zone). Decision: re-export with scale 20 into Drive folder `crop_stress_gee_ref20` so the pixels match the satellite export                                                                                                                                                                                               |
| 2026-11-04 | [name] | Reference export version 2 (scale 20), checked                        | `gee/03_export_reference.js` (scale 20); `src/check_reference_2.py`                                                                                                                                                                                                                                                                                                                           | ERA5-Land missing for the same 19 points as the satellite export; era5_sm1 matches the earlier export exactly (correlation 1.000, 100% of rows). About 25 distinct ERA5-Land and 29 SMAP pixels. ERA5-Land vs SMAP anomaly correlation: 0.59 (surface), 0.71 (root zone); per-point medians 0.55 and 0.64. Version 1 files moved to `data/raw/old_scale10000/`                                                                                                                                                                                                                                                                                                                                                                                 |
| 2026-11-04 | [name] | Stage 9: cross-check against SMAP and ERA5-Land                       | `src/09_cross_check.py`; `results/tables/stage9_*.csv`, `results/figures/stage9_*.png`; report in `results/tables/stage9_report.txt`                                                                                                                                                                                                                                                          | NDMI proxy classes vs SMAP root-zone classes: accuracy 0.537, kappa 0.31 (chance 0.33); anomaly Spearman 0.30; district-mean monthly anomaly correlation 0.79 (same month). Forecasts: RF not clearly better than climatology (+1.1 points [-3.0, +6.5]); clearly better than persistence (+9.0 [+2.5, +15.8]). Best match at lag 0, not lag 1-2                                                                                                                                                                                                                                                                                                                                                                                               |
| 2026-11-04 | [name] | Stage 9 figures reviewed                                              | `results/figures/stage9_lag_correlation.png`, `results/figures/stage9_anomaly_series.png`                                                                                                                                                                                                                                                                                                     | NDMI follows both references on the large swings (early-2019 dip, mid-2021 rise, about May 2022 peak, spring-2023 dip). Departures: about May 2022 (NDMI +4 standard units, SMAP +2), spring 2024 (NDMI -2, references near 0), mid-2025 (SMAP above NDMI). Point-level correlations (0.07-0.30) look weaker than the district-mean 0.79 because 20 m pixel noise averages out over 1,721 points                                                                                                                                                                                                                                                                                                                                               |
| 2026-12-10 | [name] | Stage 10: permutation and grouped importance                          | `src/10_importance.py`; `results/tables/stage10_*.csv`, `stage10_report.txt`; `results/figures/stage10_permutation_importance.png`, `stage10_group_importance.png`; Stage 5 Random Forest on 5,000 validation rows (2024), 5 shuffles, seed 42                                                                                                                                                | Base RMSE 0.0848. Grouped shares: optical 65.5%, rain 30.0%, season 2.1%, radar 1.5%, soil moisture 1.0%, quality flags about 0. Shuffling `NDMI_fill` alone takes RMSE to about 0.169 (worse than climatology). The retrain ablation says rain adds only about 4%, so quote the ablation for what rain adds and the grouped figure for what the model uses                                                                                                                                                                                                                                                                                                                                                                                    |
| 2026-12-10 | [name] | SHAP attempted and abandoned                                          | `shap` 0.54.1 installed; `src/10_importance.py` re-run three times                                                                                                                                                                                                                                                                                                                            | The process disappeared after "Computing SHAP values for 300 rows" with no traceback (likely a native crash or memory exhaustion on the 329 MB forest). Results from the first run remain valid. Do not re-run the script with `shap` installed unless `NO_SHAP=1` is set                                                                                                                                                                                                                                                                                                                                                                                                                                                                      |
| 2026-12-12 | [name] | Stage 11: export forecasts for the dashboard                          | `src/11_export_predictions.py`; `results/tables/stage11_predictions.csv` (one row per point and forecast month, 2024-2025), `stage11_points.csv`, `stage11_report.txt`                                                                                                                                                                                                                        | Uses the Stage 5 Random Forest (target months <= 2023, hold-out points excluded) and the Stage 4 climatology column. Adds the blend, text class labels, `low_confidence`, `split`, `spatial_holdout` and `block_id`. Low-confidence rule: low-coverage target month, or `\|RF - climatology\| > 0.15` NDMI (about the 90th percentile of the disagreement). Results: 32,514 rows (22 months, 1,721 points), reconciles with Stages 6 and 7. Blend RMSE: validation seen 0.0795, unseen 0.0743; test seen 0.0844, unseen 0.0734. Low-confidence rows 15.0% (validation 11.7%, test 18.5%); flagged rows verified to have higher blend RMSE (0.1061 vs 0.0765 on seen points). The blend's class agrees with the observed class in 77.6% of rows |
| 2026-12-12 | [name] | Postgres schema & Stage 11 database load                              | `db/schema.sql`; database `kannur`; tables `points`, `predictions`, view `district_monthly`                                                                                                                                                                                                                                                                                                   | Created database `kannur` and ran `psql -U postgres -d kannur -f db/schema.sql` to ingest `stage11_points.csv` (1,721 rows) and `stage11_predictions.csv` (32,514 rows) for the Node/React dashboard API                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                       |
| 2026-12-12 | [name] | Report built & synced through Stage 11 and Postgres                   | `report/build_report.py`; `report/Crop_Stress_Kannur_Report.docx`                                                                                                                                                                                                                                                                                                                             | Initial report built 2026-12-10 through Stage 10; fixed script path resolution (`parents[1]`), corrected Section 4.2 Moderate-class F1 wording, added Section 4.8 (Tables 8-9: Stage 11 export, `low_confidence` validation, Postgres serving), updated Limitations & Appendix A, and rebuilt DOCX (574 KB)                                                                                                                                                                                                                                                                                                                                                                                                                                    |
| 2026-12-12 | [name] | Dashboard built (Node + React + Leaflet)                              | `dashboard/server/` (Express + `pg`), `dashboard/client/` (React 18 + Vite 6 + Leaflet 1.9), `.gitignore`, `dashboard/README.md`                                                                                                                                                                                                                                                              | Built API routes (`/api/health`, `/api/summary`, `/api/points`, `/api/point/:id`, `/api/nearest` Haversine lookup) and map/chart UI showing stress classes, exploratory 50/50 blend, `low_confidence` rings, non-contiguous months, and click-anywhere nearest-cropland lookup. Syntax-checked server and built production client (`vite build` 34 modules); needs `.env` with `PGPASSWORD` to run against local `kannur`                                                                                                                                                                                                                                                                                                                      |
| 2026-12-14 | [name] | Live dashboard verified against local Postgres `kannur`               | `dashboard/server/.env`; Express API (`localhost:4000`); React/Vite client                                                                                                                                                                                                                                                                                                                    | Verified `/api/health`, `/api/summary`, `/api/points`, interactive Leaflet map, exploratory blend / stress badges, `low_confidence` rings, coordinate lookup, and 24-month SVG charts with cloud-gap breaks                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                     |
| 2026-12-15 | [name] | Ingested & audited 2026 monthly data (`kannur_monthly_2026.csv`)      | `data/raw/kannur_monthly_2026.csv` (20,652 rows: 1,721 points x 12 months, 20 m scale, missing = -9999)                                                                                                                                                                                                                                                                                       | Overall optical validity 87.96% (18,165/20,652 rows) with zero completely empty months (`2026-06` low coverage at 34.51% / 594 pts; `2026-12` at 99.36% / 1,710 pts, mid-month `mean n_s2` ~ 1.01). Trailing reanalysis lags: `rain_mm` missing in `2026-11` & `2026-12`; `soil_moist` missing in `2026-12`; `VV`/`VH` missing in `2026-09`                                                                                                                                                                                                                                                                                                                                                                                                         |
| 2026-12-15 | [name] | Extended Stages 3, 4 & 11 for 2026 (`other`) & `2027-01` forecast     | `src/03_gap_handling.py`, `src/04_features.py`, `src/11_export_predictions.py`; `results/tables/stage11_predictions.csv` (52,397 rows, 35 months: `2024-01` to `2027-01`)                                                                                                                                                                                                                       | Added causal `fill_weather_lag()` (`<= 2023` climatology fill for trailing `2026-11`/`12` weather lag, `weather_imputed = 1`) and unobserved `2027-01` target placeholder grid. Frozen `<= 2023` models scored `2026` (`split = 'other'`) and emitted 1,721 unobserved `2027-01` forecast rows (`observed` NULL). Re-loaded `kannur` via `db/schema.sql`                                                                                                                                                                                                                                                                                                                                                                                             |
| 2026-12-15 | [name] | Upgraded Postgres view & dashboard for Current vs. Future Stress      | `db/schema.sql` (`district_monthly` view), `dashboard/server/src/index.js`, `dashboard/client/src/App.jsx`, `dashboard/client/src/components/NdmiChart.jsx`                                                                                                                                                                                                                                       | Separated **Current Stress Detection (`2026-12`, Observed NDMI / `class_obs`)** from **Future Stress Prediction (`2027-01`, 1-month-ahead Blend Forecast / `class_pred`)** and **Historical Evaluation (`2024-2026`)**; added `n_observed` & `n_obs_low/moderate/high` to `district_monthly`, 1-month `Δ NDMI` trajectory comparison, 37-month chart range (`2024-01` to `2027-01`), and split header / coordinate lookup cards                                                                                                                                                                                                                                                                                                                       |
| 2026-12-25 | [name] | Bug fixes: `2027-01` flags, UI fallbacks, chart range & script compat | `src/03_gap_handling.py`, `src/11_export_predictions.py`, `src/verify_stage3.py`, `src/09_cross_check.py`, `dashboard/client/src/App.jsx`, `dashboard/client/src/components/NdmiChart.jsx`                                                                                                                                                                                                    | Fixed `2027-01` placeholder `low_conf_month`/radar ffill, `App.jsx` hold-out & cloud-gap detection fallbacks, `NdmiChart.jsx` Y-axis clipping (`[-0.58, 0.76]`) and click targets, and `verify_stage3.py`/`09_cross_check.py` year filtering; re-ran Stages 3, verify, 4, 11 and rebuilt `dashboard/client/dist`                                                                                                                                                                                                                                                                                                                                                                                                     |
| 2026-12-25 | [name] | Quick sync: Postgres reload & dynamic API/UI cleanup                  | `db/schema.sql`, `dashboard/server/src/index.js`, `dashboard/client/src/App.jsx`, `dashboard/client/src/components/KannurMap.jsx`                                                                                                                                                                                                                                                               | Reloaded `kannur` (`1,721` points, `52,397` predictions, `35` months, `0` orphans); made `missingMonths`, default `/api/points` month, point counts & date labels dynamic; added `spatial_holdout` to `/api/point/:id` & `/api/nearest`; stopped `KannurMap` from rebuilding all 1,721 markers on selection; syntax-checked server and rebuilt client                                                                                                                                                                                                                                                                                                                                                               |

## Current status (2026-12-25)

**Done:** data extraction 2019–2026 at 1,721 fixed cropland points (165,216 rows across 96 months, audited and verified); causal gap handling including trailing weather-lag imputation (`weather_imputed`) and `2027-01` forecast placeholder grid; feature table with automated leakage checks (`train <= 2023`, `val = 2024`, `test = 2025`, `other = 2026–2027`); Ridge, Random Forest and XGBoost compared with persistence, seasonal-naive and climatology baselines; spatial hold-out and 2025 test evaluation; rolling-origin and equal-history evaluations; independent cross-check against SMAP and ERA5-Land; permutation and grouped feature importance (SHAP attempted and abandoned); Stage 11 forecast export expanded to **52,397 rows across 35 months (`2024-01` to `2027-01`)** with `low_confidence` validated; Postgres database `kannur` reloaded with updated `district_monthly` view (`n_observed`, `n_obs_low/moderate/high`); Node + React/Leaflet dashboard live-verified and upgraded with a 3-mode operational switcher (**Current Stress Detection `2026-12`**, **Future Stress Prediction `2027-01`**, **Historical Evaluation `2024–2026`**) and split header/coordinate cards; DOCX report (`report/Crop_Stress_Kannur_Report.docx`) built through Stage 11 and Postgres; summary sent to the supervisor.

**Main findings so far:**

- Climatology is a strong baseline for next-month NDMI. Persistence is the weakest method.
- The Random Forest beat climatology in 2021–2024 and again in forward 2026 (`other`: RF RMSE `0.0923` vs climatology `0.1009` on seen points, `0.0869` vs `0.0973` on unseen points), but not in 2025. The gain shrinks as climatology gets more history, and a Random Forest trained on 1–2 years is about as good as a climatology built from all earlier years.
- A 50/50 average of the Random Forest and climatology is the most robust forecaster across all years including 2025 and 2026 (exploratory, chosen after seeing results).
- NDMI follows independent soil moisture at regional scale (district-mean anomaly correlation 0.79 with SMAP root zone) and moderately at point level (kappa 0.31). This is regional agreement with modelled data, not field validation.
- The fitted Random Forest relies mainly on the current optical state (65.5% of grouped permutation importance) and on rainfall (30.0%). Under retraining, rainfall adds only about 4% to RMSE, so the model's use of rain is largely substitutable.

**Next:** sync `report/build_report.py` (`report/Crop_Stress_Kannur_Report.docx`) with the 2026 (`other`) evaluation results and `2027-01` operational forecast additions; fill `[name]` placeholders in `LOG.md` / `report/build_report.py` and resolve the primary-model confusion matrix item before final submission.

**Known issue:** `shap` 0.54.1 is installed and crashes `10_importance.py`. Set `NO_SHAP=1` or uninstall it before re-running that script.

**Not planned:** KVK field data; further model tuning (2024 and 2025 have been seen); SHAP (see Stage 10).

## Decisions

- Fills are causal (use only earlier months), because interpolating across a gap would leak future data into forecasts.
- Filled values are used only as model inputs. Score models only where `optical_valid == 1` (`target_valid == 1` for targets). Unobserved future forecast rows (`2027-01`) are exported with `observed = NULL` and excluded from accuracy scoring.
- Monsoon composites often rest on 1-2 images, so they are treated as lower confidence.
- Cropland means the WorldCover cropland class. Tree crops (coconut, rubber, arecanut) are mostly outside it.
- The spatial hold-out points are excluded from training and validation and are scored only in Stage 6.
- The 2025 test set is scored once, after the models are final. Use `EVALUATE_TEST = False` in `06_evaluate.py` until then.
- Primary regression and classification model: Random Forest. XGBoost is statistically a tie (see Stage 5 results), so the choice is for interpretability.
- Wording for the report: the models beat climatology on the 2024 validation year (about 8% lower RMSE) but not on the 2025 test year, so an improvement over climatology is not established across years. Do not describe them as accurately detecting crop stress.
- The 2025 test set has been scored and is no longer untouched. Any model change must be judged by rolling-origin evaluation over several years, not by 2025 alone.
- Do not quote the pooled +14% gain over climatology from Stage 7. It is dominated by early folds where the climatology baseline had only 2-3 years of history. Report the gain per fold.
- The 50/50 RF + climatology blend is exploratory: it was proposed after the Stage 6 results were seen, so its 2024 and 2025 results are not a clean test.
- Do not choose the training window, history length or model settings by their effect on the 2025 results. 2025 has been seen.
- Proposed after the supervisor left method choices to the group (to be confirmed by the group): report Random Forest, XGBoost and the 50/50 blend with climatology side by side; present the blend as the recommended forecaster but label it exploratory (chosen after seeing results); validate against ERA5-Land and SMAP; a small GRU comparison is optional and done only if time allows.
- The NDMI-versus-reference comparison (Stage 9, part 1) is the main independent validation. The forecast-versus-reference comparison (part 2) is descriptive only, because the forecast inputs (ERA5-Land soil moisture, CHIRPS rainfall) are themselves correlated with SMAP.
- Wording for the report: NDMI stress classes agree moderately with independent soil moisture (kappa about 0.3 at point level, anomaly correlation about 0.8 at district level, same month). This is regional agreement with modelled reference data, not field validation.
- SHAP is not used in the report (the Stage 10 attempt crashed). What the model uses is reported from grouped permutation importance, and what a feature group adds from the Stage 6 retrain ablations. Quote each only for its own question.
- Dashboard architecture: the web side (React, Node, Postgres) never loads the model or the feature table; it reads the frozen Stage 11 tables. The UI separates **Current Stress Detection** (`Observed NDMI` / `class_obs` for the latest clear satellite month, `2026-12`) from **Future Stress Prediction** (1-month-ahead exploratory `Blend` / `class_pred` for `2027-01`) and **Historical Evaluation** (`2024–2026`).
- The Stage 11 `blend` column is the exploratory forecaster. The dashboard labels it as such. Class names are stress classes: "High" means high stress (NDMI below 0).
- `low_confidence = 1` triggers when the target month has `<50%` valid points, trailing weather reanalysis inputs were imputed (`weather_imputed = 1`), or `|RF - climatology| > 0.15` NDMI (the 90th percentile of disagreement in 2024–2025, verified on 2026-12-12 to isolate higher blend RMSE `0.1061 vs 0.0765` and lower class accuracy `64.7% vs 79.7%`).

## Known limitations

- Stress classes are thresholds on NDMI itself, so classification results show forecasting skill on a proxy label, not validated crop stress.
- No field data. ERA5-Land (about 9 km) and SMAP are modelled or coarse products, so validation is regional and shows agreement, not field accuracy.
- The climatology fill for training rows includes later training years, so it is slightly leaky for training rows only. Validation, test, and forward (`other`) rows use a climatology built from 2023 and earlier.
- 2025 has little usable monsoon data (June to August mostly empty), so monsoon test results rest on few rows.
- Single study district (Kannur), 2019–2026; findings may not transfer to other regions or crops.
- The spatial hold-out covers only 5 blocks of 0.1 degrees (224 points), so "unseen location" results rest on few independent areas. Report block-level intervals and consider block cross-validation.
- Empty or thin months: `2024-07` and `2025-08` have 0 scorable rows; `2025-07` (344 rows) and `2026-06` (594 rows, 34.5%) are low-coverage monsoon months.
- `2026-12` is a mid-month snapshot (`mean n_s2 ≈ 1.01`), and trailing reanalysis lags in `2026-11`/`2026-12` (`rain_mm`) and `2026-12` (`soil_moist`) required causal `<= 2023` climatology imputation (`weather_imputed = 1`) to generate the `2026-12` and `2027-01` forecasts (flagged as `low_confidence = 1`).
- The reference products have only about 25-29 independent pixels over the district, and ERA5-Land and SMAP agree only moderately on monthly anomalies (correlation about 0.6-0.7). The cross-check is therefore a regional, low-resolution test, and its agreement is capped by how well the two references agree with each other.
- Agreement of the forecasts with SMAP is partly inherited from the inputs (ERA5-Land soil moisture and CHIRPS rainfall correlate with SMAP), so it does not validate the optical part of the forecast. Observed NDMI is not an upper bound for agreement: it contains pixel-level noise that the smoother forecasts do not.
- Primary evaluation covers two years (2024–2025) plus one forward year (2026). The RF gain over climatology was `+7.8%` in 2024, `-1.3%` in 2025, and `+8.5%` in 2026 (seen points), showing substantial year-to-year variability.
- The features at month t cannot see rainfall in month t+1, but an oracle model given next-month rain gained little (Stage 7), so this is not the main reason for the weak 2025 result. The May 2025 and November 2024 failures are unexplained.
- The Random Forest is sensitive to the training window. For the 2025 test, training on 2023-2024 gives +13.6% over an equal-history climatology, but adding 2022 (2022-2024) gives -10.0%. The cause is not known.

## Open items

- ~~Run the July 2022 coverage check.~~ Done 2026-11-03: July 2022 has 99.6% valid points from about one image per point in a month with about 1,370 mm of rain. NDMI (0.23) is in line with June (0.22) and September (0.27); red reflectance is lower (0.051 vs 0.097 in June). No clear contamination, but it is a single-acquisition month, so treat it as low confidence. Optional: list the July 2022 scene dates and cloud percentages in GEE to confirm.
- Decide whether to test neighbourhood averaging for pixel noise (side experiment after Stage 6).
- Optional: test whether 2018 data is usable.
- KVK / Krishibhavan request: not pursued (decision 2026-10-30). Revisit only if the supervisor requires field data.
- ~~Confirm with supervisor~~ (reference-based validation, "current stress detection" wording, LSTM/GRU). Answered 2026-11-04: the supervisor left method choices to the group, so these are group decisions (see Decisions).
- Choose one primary model name for the report (RF vs XGBoost tie) and make the saved confusion-matrix figure match.
- ~~Stage 4: lag features and the next-month target.~~ Done 2026-10-31 (extended for 2026–2027 on 2026-12-15)
- ~~Stage 5: train models (Ridge, Random Forest, XGBoost) and evaluate against baselines.~~ Done 2026-10-31, rerun 2026-11-03
- ~~Stage 6: run `src/06_evaluate.py`.~~ Done 2026-11-03, test sets included (see Stage 6 section).
- ~~Rolling-origin evaluation, rain-anomaly diagnostic and oracle ablation.~~ Done 2026-11-03 (Stage 7 section).
- ~~Equal-history comparison.~~ Done 2026-11-03 (Stage 8 section).
- Optional diagnostic: which training year flips the 2025 result (leave-one-year-out), plus a check with several random seeds. Diagnostic only. Do not use it to choose training years by their effect on 2025.
- Look at April-May 2025 directly (actual vs predicted NDMI, timing of the rain within May) to understand the over-prediction. Optional.
- ~~Reference export and cross-check~~ Done 2026-11-04 (Stage 9 section). SMAP L4 is model-only during the 2019 and 2022 instrument outages; optional: repeat part 1 excluding those months.
- ~~SHAP on the Random Forest, then report figures.~~ Importance analysis done 2026-12-10 (Stage 10 section): permutation and grouped importance and their figures are complete. SHAP was attempted and abandoned (it crashes with `shap` 0.54.1); the report uses the grouped permutation results and the Stage 6 ablations instead.
- ~~Dashboard: forecast, climatology and a low-confidence flag where they disagree strongly; precomputed predictions, not live models.~~ Done 2026-12-12 (`dashboard/server/` + `dashboard/client/`), live-verified 2026-12-14, and upgraded 2026-12-15 with Current Detection (`2026-12`) vs. Future Prediction (`2027-01`) modes.
- ~~Reconcile the Stage 11 summary with earlier stages.~~ Done 2026-12-12 (32,514 rows for 2024–2025) and reconciled again on 2026-12-15 (52,397 rows across 35 months, `2024-01` to `2027-01`).
- ~~Check the low-confidence flag: is the error of flagged rows larger than that of unflagged rows (RMSE of the blend by `low_confidence`, seen points)?~~ Done 2026-12-12 (added to `src/11_export_predictions.py`): yes — on seen points, flagged rows have blend RMSE 0.1061 (64.7% acc) vs 0.0765 (79.7% acc) for unflagged rows. Both causes add signal: low-coverage only 0.0933 (1,487 rows), disagreement > 0.15 NDMI 0.1119 (2,981 rows). Retained for the UI.
- ~~Load `stage11_points.csv` and `stage11_predictions.csv` into Postgres using `db/schema.sql`.~~ Done 2026-12-12 and reloaded 2026-12-15 (`52,397` rows, `35` months) with updated `district_monthly` view.
- ~~Record the dashboard build status (stack, hosting, what it shows) once it exists.~~ Done 2026-12-12 & verified live 2026-12-14 / 2026-12-15.
- ~~Write the report sections (Methods, Data, Evaluation) from this log.~~ Done 2026-12-10 (`report/build_report.py`, `report/Crop_Stress_Kannur_Report.docx`) and synced 2026-12-12 through Stage 11, `low_confidence` validation, and Postgres. **Remaining:** update `report/build_report.py` to include the 2026 forward evaluation (`other`) and `2027-01` operational forecast summary.
- Optional: add a district-mean panel to the Stage 9 lag figure so the point-level and district-level correlations appear together.
- Optional: small GRU comparison on the rolling-origin folds, only if time allows.
- ~~Discuss with supervisor how to frame the results~~ Summary sent 2026-11-04; no further action unless the supervisor asks.

## 2026-10-30 - Ground Truth Strategy Update

Note: partly superseded by the 2026-10-31 Label Design Decision. Stress labels from VHI/CWSI are deferred; NDMI classes remain the primary label, and ERA5/SMAP are used for cross-checking only.

### Decision

Not using KVK field data as the primary ground truth.

### Why not KVK

- KVKs mainly hold crop calendars, soil test records and demonstration plot details, not continuous soil-moisture time series.
- Getting data would need official letters, repeated visits and approvals, with an uncertain outcome and timeline.
- Collecting our own field measurements on every Sentinel-2 pass date is not practical within the project schedule.

### Approach

Use public reference/proxy data to validate the models:

- **Moisture reference:** ERA5-Land (primary) and NASA SMAP soil moisture for the Kannur region.
- **Stress labels (deferred):** Vegetation Health Index (VCI/TCI) or a CWSI-style index could be used to create Low/Moderate/High classes.
- **Extra input features:** CHIRPS/IMD rainfall (CHIRPS is already a feature).
- **Optional:** a few spot readings with a low-cost soil moisture sensor as a sanity check. If used, calibrate against oven-dried soil samples and take readings in January to April, when Sentinel-2 coverage is good.

### Limitations

- Reference products are coarse (about 9 km or more) compared to Sentinel-2 (10-20 m), so validation will be at an aggregated regional level, not individual fields.
- These are modelled/proxy values, not direct in-situ measurements, so results show agreement with reference data and not absolute field accuracy.
- Monsoon cloud cover in Kannur creates gaps in optical data. These are handled with a causal climatology fill (Stage 3) and Sentinel-1 radar as an input feature, not with interpolation, which would leak future data.
- Findings may not generalise to other regions or crop types.
- To be confirmed with supervisor that reference-based validation is acceptable.

## 2026-10-31 - Stage 4: What the Feature Table Does and Why

### Purpose

Stage 3 produced `monthly_filled.csv` - one row per (point, month) with gap-filled satellite values.
That format is not usable for forecasting as-is, because a model needs to see _past context_ on the left and _the future outcome_ on the right.
Stage 4 restructures the data into exactly that format:

> **One row = everything known at or before month t -> target is the real NDMI at month t+1.**

### What it builds

| Added column group                                                                | Why                                                                                                                                                                          |
| --------------------------------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| **Lag features** (lags 1-3 for NDMI, NDVI, NDWI, rain, soil moisture, VV, VH)     | Gives the model a short memory - recent trends matter for next-month moisture                                                                                                |
| **Cumulative rain** (`rain_sum2`, `rain_sum3`)                                    | Accumulated rainfall over 2-3 months is a stronger drought/stress signal than a single month                                                                                 |
| **NDMI rate of change** (`NDMI_diff1`)                                            | Captures whether vegetation moisture is recovering or declining                                                                                                              |
| **Seasonal signals** (`month_sin`, `month_cos`)                                   | Encodes the time of year smoothly so the model knows it is in monsoon, pre-kharif, etc.                                                                                      |
| **Target columns** (`target_NDMI`, `target_delta`, `target_class_proxy`)          | The thing to predict; uses the **real, unfilled** NDMI only - filled values are never a target                                                                               |
| **Baseline predictions** (`base_persistence`, `base_seasonal_naive`, `base_clim`) | Simple reference forecasts that any ML model must beat to be useful                                                                                                          |
| **Split labels** (`split_time`: train/val/test/other)                             | Time-based split so the model always predicts into the future, never the past                                                                                                |
| **Spatial hold-out flag** (`spatial_holdout`)                                     | About 20% of 0.1 degree grid blocks (224 points, about 13% of points) are held back entirely; tests whether the model generalises to unseen locations, not just unseen times |

### Why leakage checks matter

"Data leakage" means accidentally giving the model information it would not have in real deployment (e.g. using next month's rainfall to predict next month's stress).
The script runs seven checks:

1. Target month is exactly one month after the feature month - no off-by-one.
2. `target_NDMI` matches the raw CSV value for the next month - no accidental overwrite.
3. Lag values match the filled values from 1-3 months earlier - shifts are correct.
4. No target column name appears in the feature list.
5. Scrambling all data after June 2024 does not change any feature or baseline for months up to June 2024 - causality holds end-to-end.
6. Train, validation and test do not overlap in target time.
7. Hold-out blocks never appear among the training blocks.

### Scorable rows vs. all rows

All rows are kept (even where `target_valid = 0`) so the table has full context.
Rows with a missing target cannot be used for training, so they are dropped at training time.
**RMSE and classification metrics are computed only on `target_valid == 1` rows** - months where Sentinel-2 actually observed the field.
Filled targets would give artificially smooth errors and hide real model weaknesses.

### What comes next (Stage 5)

Train Ridge regression, Random Forest and XGBoost on the training split and compare their RMSE on scorable val rows against the three baselines.
The spatial hold-out set is kept frozen until a final model is chosen.

## 2026-10-31 - Label Design Decision

### Decision

Keep **`target_NDMI`** (real, unfilled Sentinel-2 NDMI at month t+1) as the primary regression target.
Keep **`target_class_proxy`** (Low / Moderate / High derived from NDMI thresholds) as the primary classification target.
Do **not** replace or supplement these with ERA5-Land soil-moisture percentile classes as a training label.

### Thresholds for target_class_proxy

| Class           | Value | NDMI range      |
| --------------- | ----- | --------------- |
| Low stress      | 0     | NDMI >= 0.2     |
| Moderate stress | 1     | 0 <= NDMI < 0.2 |
| High stress     | 2     | NDMI < 0        |

### Why not ERA5-Land percentile as the label

- `soil_moist` and its lags (1-3 months) are already in the **feature set**.
  Using next-month ERA5-Land soil moisture as the **label** would mean the model learns
  to forecast ERA5 from ERA5 - not to forecast crop stress from satellite imagery.
  This is a data-leakage risk that would produce artificially good RMSE but a useless model.
- ERA5-Land resolution is about 9 km. Labels derived from it would mask the 10-20 m spatial
  variation that Sentinel-2 provides. The 1,721 points fall into only about 25 ERA5-Land and 29 SMAP
  pixels (counted in the 2026-11-04 reference check, version 2), so many points would share the same label regardless of local conditions.
- `target_NDMI` directly answers the project question: will the crop canopy be water-stressed
  next month? ERA5 soil moisture answers a related but different question.

### Why NDMI is the right primary label

- It is the raw, unfilled Sentinel-2 observation - no model output, no proxy index from another product.
- There is no temporal leakage: the target is NDMI at month t+1, while NDMI at month t and its lags are inputs. The model forecasts the next month and does not see it.
- It is at the same spatial scale as the input features (10-20 m).
- It is a well-established index for crop water stress detection in the literature.
- Caveat: the Low/Moderate/High classes are thresholds on this same index, so classification scores measure forecasting of a proxy label, not validated crop stress.

### Role of ERA5-Land in the project

| Use                                    | How                                                                                                                                 |
| -------------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------- |
| Input feature                          | `soil_moist` + lags 1-3 already in `features.csv`                                                                                   |
| Cross-check / validation (report only) | After Stage 6, compute ERA5-Land percentile per point on the val/test set and show agreement in a table - **not used for training** |

### Thermal signal (LST / CWSI)

Noted as a possible secondary label but **deferred**. Would require an additional GEE export
(Landsat or MODIS LST). Not worth the time cost before Stage 6 is complete.
Revisit if the NDMI-based model shows weak performance in dry months.

## 2026-10-31 - Reference Data Export Decision (ERA5-Land / SMAP / LST)

### Decision

**Deferred until after model training.** Do not block model training on this export.

### What the export would contain

- ERA5-Land soil moisture layers (volumetric, pixel-level grid across Kannur), including deeper layers
- ERA5-Land skin temperature and 2 m air temperature
- NASA SMAP Level-3 soil moisture (check the GEE catalogue for the current dataset and date coverage)
- Period: 2015-2025 (monthly)

### Why it is not needed before Stage 6

- `features.csv` is already complete - ERA5-Land soil moisture is already sampled at all 1,721 cropland points and is in the feature set.
- This export is **for report validation only** - to show that model predictions agree with an independent reference source. It is not a training input.
- SMAP and LST are not in the current feature set; adding them would require re-running Stage 4, which is not justified unless Stage 6 results are weak.

### Plan

Run the GEE export as a background task in parallel with Stage 6 evaluation (it is small).
Use the output for a cross-check table and map in the report.
If results are weak in dry months, revisit adding skin temperature as an input feature and re-run Stage 4.

## 2026-11-03 - Stage 5: Results (rerun, hold-out excluded from training)

Numbers below are from the corrected rerun (see the correction section further down). Models are trained on 74,948 rows from 1,497 points and scored on the 14,792 scorable 2024 validation rows (target_valid = 1, spatial_holdout = 0).

### Models trained and why these three

| Model                | Why included                                                                                                                           |
| -------------------- | -------------------------------------------------------------------------------------------------------------------------------------- |
| **Ridge regression** | Linear baseline - shows how much signal is linearly separable. Needs StandardScaler because it is sensitive to feature scale.          |
| **Random Forest**    | Ensemble of decision trees, handles non-linearity and mixed feature types well, robust to outliers, gives feature importance for free. |
| **XGBoost**          | Gradient-boosted trees, often stronger than RF on tabular data, handles NaN natively, faster to tune.                                  |

Both RF and XGBoost were run for regression (predict `target_NDMI`) and classification (predict `target_class_proxy`: Low / Moderate / High stress). Hyperparameters have not been tuned.

### Regression results (val, 14,792 rows)

| Model               | RMSE       | MAE        | R2         | RMSE vs climatology |
| ------------------- | ---------- | ---------- | ---------- | ------------------- |
| base_persistence    | 0.1320     | 0.0909     | 0.5222     | worse               |
| base_seasonal_naive | 0.0989     | 0.0706     | 0.7315     | worse               |
| base_clim           | 0.0933     | 0.0705     | 0.7610     | -                   |
| Ridge               | 0.1077     | 0.0836     | 0.6818     | worse               |
| **Random Forest**   | **0.0860** | **0.0637** | **0.7970** | -7.8%               |
| XGBoost             | 0.0874     | 0.0649     | 0.7906     | -6.3%               |

Random Forest beats the best baseline (climatology) by 7.8% RMSE (9.6% MAE). Ridge fails to beat any baseline except persistence. Persistence is the weakest forecaster, consistent with the Stage 3 gap-fill result. Confidence intervals are still to be computed (Stage 6).

### Classification results (val, 14,792 rows)

| Method              | Accuracy | wF1    | F1 Low | F1 Moderate | F1 High |
| ------------------- | -------- | ------ | ------ | ----------- | ------- |
| base_majority_class | 0.4302   | 0.2588 | 0.602  | 0.000       | 0.000   |
| base_persistence    | 0.6937   | 0.6918 | 0.783  | 0.527       | 0.718   |
| base_seasonal_naive | 0.7622   | 0.7625 | 0.826  | 0.606       | 0.822   |
| base_clim           | 0.7543   | 0.7602 | 0.823  | 0.614       | 0.812   |
| Random Forest       | 0.7841   | 0.7802 | 0.848  | 0.620       | 0.837   |
| XGBoost             | 0.7824   | 0.7814 | 0.846  | 0.634       | 0.831   |

The models are about 9 points of accuracy above persistence but only about 2-3 points above seasonal-naive and climatology. Moderate stress is the hardest class (F1 about 0.62-0.63, only 0.006-0.028 above the baselines); it is a transitional class with NDMI values near the thresholds (0 and 0.2). Most of the classification skill comes from seasonality. RF and XGBoost are a tie (XGBoost has marginally higher weighted F1 here, so the saved confusion-matrix figure shows XGBoost).

### Top-10 features (Random Forest regressor, impurity importance)

| Rank | Feature        | Importance |
| ---- | -------------- | ---------- |
| 1    | NDMI_fill      | 0.313      |
| 2    | rain_sum3      | 0.123      |
| 3    | rain_mm        | 0.080      |
| 4    | rain_sum2      | 0.079      |
| 5    | rain_mm_lag1   | 0.074      |
| 6    | NDMI_fill_lag1 | 0.032      |
| 7    | NDVI_fill      | 0.029      |
| 8    | NDMI_diff1     | 0.024      |
| 9    | month_cos      | 0.019      |
| 10   | NDWI_fill      | 0.015      |

Current NDMI (about 31%) is the strongest single predictor. The four rainfall features together carry about 36%. Impurity importance splits credit among correlated features and is biased, so do not claim that rainfall "drives" stress from this table alone; confirm with the Stage 6 ablations, permutation importance and SHAP. Stage 10 (below) has now checked this: grouped permutation puts optical at 65.5% and rain at 30.0%, and under retraining rain is worth about 4% of RMSE, so the "about 36% from rainfall" reading of this impurity table should not be quoted.

### Model chosen going forward

**Random Forest** is kept as the primary model: it is marginally better on regression RMSE, a tie on classification, and easy to interpret. The difference to XGBoost (0.0860 vs 0.0874 RMSE) is small and should not be presented as a clear win.

### What the spatial hold-out is for

224 points in about 20% of the 0.1 degree grid blocks are excluded from training and validation (true for the rerun; see the correction below for the first run).
They are scored in Stage 6 to test whether the model **generalises to completely unseen locations** - a stricter test than time-based validation alone.

### What comes next (Stage 6)

- Run `src/06_evaluate.py`: scores on seen and unseen points, bootstrap intervals, error by month, feature-group ablations. Validation first (`EVALUATE_TEST = False`), then 2025 once.
- Run **SHAP** on the RF regressor.
- Produce the **ERA5/SMAP cross-check table** using the deferred GEE export.
- Final report figures: feature importance, SHAP summary, predicted vs actual map.

## 2026-11-03 - Correction: hold-out points were in training in the first Stage 5 run

### What happened

The first version of `05_train.py` selected training rows with `split_time == "train"` only. The 224 spatial hold-out points were therefore in the training data (86,203 train rows from all 1,721 points), although this log stated they were never seen during training. This was found by reading the script; the row count matched all points (91,366 scorable train rows minus 5,163 rows without full lags = 86,203).

### Effect

- Validation scores were not materially affected, because validation rows already excluded the hold-out points.
- A Stage 6 hold-out test on the first-run models would have been invalid (the model would already know those locations).

### Fix

Training now filters on `split_time == "train"` and `spatial_holdout == 0`, with an assertion in the script. Rerun: 74,948 train rows from 1,497 points.

### First run vs rerun (val, 14,792 scorable rows)

| Metric                 | First run       | Rerun           |
| ---------------------- | --------------- | --------------- |
| Ridge RMSE             | 0.1075          | 0.1077          |
| Random Forest RMSE     | 0.0862          | 0.0860          |
| XGBoost RMSE           | 0.0872          | 0.0874          |
| RF accuracy / wF1      | 0.7843 / 0.7806 | 0.7841 / 0.7802 |
| XGBoost accuracy / wF1 | 0.7794 / 0.7781 | 0.7824 / 0.7814 |

### Other fixes made at the same time

- Classification baselines (persistence, seasonal-naive, climatology, most-common-class) were added; previously accuracy had no reference point.
- The saved confusion matrix was hard-coded to XGBoost; it now plots the classifier with the higher weighted F1.
- The first-run classification table in this log listed XGBoost F1 High as 0.837; the script output was 0.829. Corrected.
- Corrected wording elsewhere in this log: NDMI at month t and its lags are features (only the next-month NDMI is the target); the points do not all lie in one ERA5-Land cell; the hold-out is 20% of blocks (about 13% of points); gap handling uses a causal fill and not interpolation; the four rainfall features carry about 36% of RF importance.

## 2026-11-03 - Stage 6: first full evaluation (validation and test)

The script default was `EVALUATE_TEST = True`, so the 2025 test sets were scored in the first run. They must not be used to tune models. Seen = training-area points, unseen = spatial hold-out points (5 blocks). All rows are scorable (real next-month observation).

### Regression RMSE

| Set                | n      | Persistence | Seasonal naive | Climatology | Random Forest | XGBoost |
| ------------------ | ------ | ----------- | -------------- | ----------- | ------------- | ------- |
| val_seen (2024)    | 14,792 | 0.1320      | 0.0989         | 0.0933      | 0.0860        | 0.0874  |
| val_unseen (2024)  | 2,116  | 0.1105      | 0.0915         | 0.0868      | 0.0829        | 0.0838  |
| test_seen (2025)   | 13,654 | 0.1235      | 0.1077         | 0.0971      | 0.0984        | 0.0982  |
| test_unseen (2025) | 1,952  | 0.1030      | 0.1009         | 0.0865      | 0.0847        | 0.0857  |

### Random Forest RMSE gain vs climatology (%), median [95% interval]

| Set         | Resample points   | Resample months     | Resample blocks    |
| ----------- | ----------------- | ------------------- | ------------------ |
| val_seen    | +7.8 [+6.1, +9.5] | +8.3 [-10.4, +22.6] | +7.9 [+3.8, +10.4] |
| val_unseen  | +4.6 [-0.0, +8.4] | +3.0 [-19.0, +21.0] | +4.5 [-8.7, +14.8] |
| test_seen   | -1.3 [-3.8, +1.0] | -1.1 [-21.9, +16.1] | -1.4 [-6.1, +2.6]  |
| test_unseen | +2.1 [-5.2, +8.0] | +2.6 [-22.1, +18.1] | +2.1 [-0.6, +5.8]  |

Resampling points alone is too optimistic because all points share each month's weather. Month-level intervals (11 clusters) are very wide and include zero everywhere.

### Classification accuracy

| Set         | Persistence | Seasonal naive | Climatology | Random Forest | XGBoost |
| ----------- | ----------- | -------------- | ----------- | ------------- | ------- |
| val_seen    | 0.694       | 0.762          | 0.754       | 0.784         | 0.782   |
| val_unseen  | 0.730       | 0.774          | 0.773       | 0.796         | 0.791   |
| test_seen   | 0.677       | 0.725          | 0.719       | 0.711         | 0.709   |
| test_unseen | 0.731       | 0.745          | 0.755       | 0.733         | 0.736   |

On 2025 the models are below the seasonal and climatology baselines (test_seen accuracy gain vs seasonal naive -1.5 points, interval by points [-2.4, -0.5]).

### Error by target month (seen points, RMSE: Random Forest vs climatology)

Random Forest is better than climatology in 9 of 11 scored months in 2024 and 5 of 11 in 2025. Largest failures: November 2024 (0.123 vs 0.082) and May 2025 (0.156 vs 0.097). May 2025 had the highest May rainfall in the dataset (mean 682 mm against 98-421 mm in other years). The rain explanation was tested in Stage 7 and is not supported (oracle with next-month rain gained little; the error had the opposite sign to the rain anomaly). Both months remain unexplained.

### Ablations (RF retrained, 150 trees, val_seen; climatology RMSE 0.0933)

| Configuration         | Features | RMSE   | Gain vs climatology |
| --------------------- | -------- | ------ | ------------------- |
| All features          | 38       | 0.0869 | +6.8%               |
| Without rain          | 32       | 0.0906 | +3.0%               |
| Without optical       | 25       | 0.1273 | -36.4%              |
| Without soil moisture | 34       | 0.0873 | +6.4%               |
| Without radar         | 30       | 0.0883 | +5.4%               |
| Without season        | 36       | 0.0871 | +6.7%               |
| Without quality flags | 33       | 0.0870 | +6.8%               |
| Rain + season only    | 8        | 0.1508 | -61.6%              |
| Optical + season only | 15       | 0.0989 | -6.0%               |

### Reading of the results (as of this run)

- Current and lagged optical indices are essential: they carry both the current state and the identity of each point. The "rain + season only" model has no point-specific information, so it is not a fair "no satellite" test.
- Optical features alone (with season) do not beat climatology. The gain over climatology comes from combining them with rainfall (about 3.8 points) and some from radar (about 1.4 points). Soil moisture, season and quality flags add nothing measurable (differences of 0.0002-0.0004 RMSE are within noise; single seed).
- Unseen locations score about as well as seen locations, so there is no sign of spatial overfitting, but the unseen set is only 5 blocks and its intervals are wide.
- The improvement over climatology seen in 2024 did not repeat in 2025. With two evaluation years, no reliable improvement can be claimed.

## 2026-11-03 - Stage 7: rolling-origin evaluation and diagnostics

For each test year the models are trained on rows whose target month is before that year (hold-out points excluded), and the climatology baseline is recomputed from earlier years only. Seen points, scorable rows. Folds use 2, 3, 4, 5 and 6 years of history respectively.

### RMSE by test year

| Test year | Rows   | Persistence | Seasonal naive | Climatology | Random Forest | XGBoost | Blend (exploratory) | Oracle |
| --------- | ------ | ----------- | -------------- | ----------- | ------------- | ------- | ------------------- | ------ |
| 2021      | 17,202 | 0.1382      | 0.1170         | 0.1237      | 0.0934        | 0.0940  | 0.0947              | 0.0928 |
| 2022      | 15,103 | 0.1333      | 0.1229         | 0.1207      | 0.0951        | 0.0941  | 0.0967              | 0.0942 |
| 2023      | 15,192 | 0.1331      | 0.1440         | 0.1054      | 0.0927        | 0.0924  | 0.0892              | 0.0903 |
| 2024      | 14,792 | 0.1320      | 0.0989         | 0.0933      | 0.0860        | 0.0874  | 0.0796              | 0.0890 |
| 2025      | 13,654 | 0.1235      | 0.1077         | 0.0930      | 0.0975        | 0.0987  | 0.0819              | 0.0934 |

### Gain vs climatology (RMSE, %)

| Test year | RF    | XGBoost | Blend | Oracle | RF on rows with a real current-month input | Months RF better |
| --------- | ----- | ------- | ----- | ------ | ------------------------------------------ | ---------------- |
| 2021      | +24.5 | +24.0   | +23.4 | +25.0  | +25.0                                      | 9/12             |
| 2022      | +21.2 | +22.0   | +19.8 | +21.9  | +24.4                                      | 8/11             |
| 2023      | +12.1 | +12.3   | +15.4 | +14.3  | +13.2                                      | 8/12             |
| 2024      | +7.8  | +6.4    | +14.7 | +4.7   | +7.6                                       | 9/11             |
| 2025      | -4.8  | -6.1    | +11.9 | -0.3   | -3.7                                       | 5/11             |

### Class accuracy (thresholded predictions)

| Test year | Persistence | Seasonal naive | Climatology | RF    | Blend |
| --------- | ----------- | -------------- | ----------- | ----- | ----- |
| 2021      | 0.626       | 0.680          | 0.664       | 0.735 | 0.721 |
| 2022      | 0.613       | 0.657          | 0.658       | 0.703 | 0.705 |
| 2023      | 0.691       | 0.642          | 0.729       | 0.768 | 0.792 |
| 2024      | 0.694       | 0.762          | 0.754       | 0.780 | 0.796 |
| 2025      | 0.677       | 0.725          | 0.733       | 0.702 | 0.759 |

### Pooled over all folds (RF RMSE gain vs climatology, %, median [95% interval])

Seen points: +14.1 [+4.7, +22.0] (resampling 57 year-months), +14.5 [+12.2, +16.5] (21 blocks). Unseen points: +14.9 [+5.2, +23.5] (year-months), +15.1 [+0.9, +18.9] (5 blocks). These pooled numbers are dominated by the early folds and should not be quoted as the model's expected gain (see below).

### Reading of the results

- The RF error is roughly constant across years (0.086-0.098) while the climatology error falls as it gains history (0.124 with 2 years, 0.093 with 6 years). The shrinking gain therefore mostly reflects a better baseline. With 5-6 years of history, climatology is hard to beat: +7.8% in 2024 and -4.8% in 2025. The idea that the model reaches climatology-level accuracy with far less history (data efficiency) was tested in Stage 8 and is only partly supported.
- The fill-leak sensitivity check (rows with a real current-month input) gives almost the same gains, so the Stage 3 fills are not driving these results. Unseen points do as well as seen points.
- Oracle: giving the model next-month rain changes little (2024: +4.7 vs +7.8 for the normal model; 2025: -0.3 vs -4.8). Not knowing future rain is not the main limit.
- Diagnostic A (57 year-months): the correlation of RF bias with next-month rain anomaly is +0.20 (Pearson) and +0.05 (Spearman), the opposite sign to the hypothesis and weak. In May 2025 the model over-predicted NDMI by 0.128 in a month that was 409 mm wetter than normal; the oracle error (0.131) was still far above climatology (0.098). November 2024 (RF 0.123 vs 0.082, oracle 0.123, rain anomaly -52 mm) is also unexplained.
- The 50/50 blend with climatology beats climatology in 2023-2025 on RMSE (+15.4, +14.7, +11.9%) and in every fold on class accuracy (+5.7, +4.7, +6.3, +4.2, +2.6 points). It was proposed after seeing the Stage 6 results, so the 2024 and 2025 results are not a clean test; 2021-2022 were not used to motivate it, and there the blend is about equal to or slightly worse than RF.

## 2026-11-03 - Stage 8: equal-history comparison

For each test year and history length, the Random Forest is trained only on the target months of the H years before the test year (hold-out points excluded) and the climatology is built from the same H years. "All" means every year before the test year. Seen points, scorable rows, one seed (42). The blend (50/50 RF and climatology) is exploratory.

### RF gain vs equal-history climatology (RMSE, %)

| Test year | 1 yr  | 2 yrs | 3 yrs | 4 yrs | 5 yrs | all   |
| --------- | ----- | ----- | ----- | ----- | ----- | ----- |
| 2021      | +17.0 | +24.5 | -     | -     | -     | +24.5 |
| 2022      | +17.0 | +14.8 | +21.2 | -     | -     | +21.2 |
| 2023      | +32.6 | +28.3 | +23.9 | +12.1 | -     | +12.1 |
| 2024      | +10.1 | +16.0 | +14.2 | +10.1 | +7.8  | +7.8  |
| 2025      | +14.9 | +13.6 | -10.0 | -10.7 | -10.5 | -4.8  |

### Blend gain vs equal-history climatology (RMSE, %, exploratory)

| Test year | 1 yr  | 2 yrs | 3 yrs | 4 yrs | 5 yrs | all   |
| --------- | ----- | ----- | ----- | ----- | ----- | ----- |
| 2021      | +19.9 | +23.4 | -     | -     | -     | +23.4 |
| 2022      | +18.2 | +16.4 | +19.8 | -     | -     | +19.8 |
| 2023      | +25.3 | +22.4 | +20.3 | +15.4 | -     | +15.4 |
| 2024      | +18.1 | +19.1 | +17.8 | +15.6 | +14.7 | +14.7 |
| 2025      | +19.9 | +20.3 | +10.2 | +7.8  | +8.3  | +11.9 |

### Test years 2024 and 2025 pooled (identical rows for every history length, 28,446 rows)

| History | Climatology RMSE | RF RMSE | Blend RMSE | RF gain, resampling year-months | RF gain, resampling blocks | Blend gain, resampling year-months |
| ------- | ---------------- | ------- | ---------- | ------------------------------- | -------------------------- | ---------------------------------- |
| 1 yr    | 0.1047           | 0.0916  | 0.0847     | +11.5 [-1.2, +24.0]             | +12.1 [+9.2, +15.4]        | +19.0 [+13.4, +24.1]               |
| 2 yrs   | 0.1058           | 0.0902  | 0.0850     | +14.0 [-0.8, +27.3]             | +14.9 [+12.5, +16.9]       | +19.7 [+12.3, +26.3]               |
| 3 yrs   | 0.0971           | 0.0942  | 0.0830     | +2.6 [-15.0, +20.6]             | +2.7 [-1.0, +7.0]          | +14.3 [+7.3, +20.6]                |
| 4 yrs   | 0.0935           | 0.0932  | 0.0822     | +0.4 [-15.6, +15.1]             | +0.3 [-2.6, +3.0]          | +11.9 [+5.3, +17.6]                |
| 5 yrs   | 0.0918           | 0.0928  | 0.0810     | -0.9 [-17.3, +11.8]             | -1.1 [-4.5, +1.8]          | +11.8 [+6.3, +16.3]                |
| all     | 0.0932           | 0.0917  | 0.0807     | +1.9 [-12.8, +13.0]             | +1.6 [-1.6, +4.4]          | +13.4 [+9.2, +17.2]                |

### Random Forest with short history vs climatology from all history (2024-2025 pooled)

| RF history | RF RMSE | Climatology (all history) RMSE | Gain  | 2024  | 2025  | Interval (year-months) |
| ---------- | ------- | ------------------------------ | ----- | ----- | ----- | ---------------------- |
| 1 yr       | 0.092   | 0.093                          | +1.7% | +3.0% | +0.3% | [-8.8, +11.0]          |
| 2 yrs      | 0.090   | 0.093                          | +3.5% | +5.3% | +1.1% | [-7.9, +11.7]          |
| 3 yrs      | 0.094   | 0.093                          | -1.1% | +6.8% | -9.0% | [-17.3, +13.3]         |

### Reading of the results

- With 1-2 years of history the RF beats an equally short climatology by about 12-14% (pooled), and with 3 or more years the pooled gain falls to about zero. This fits the data-efficiency idea, but the pooled drop is driven by 2025. In 2024 the RF stays ahead at every history length (+7.8 to +16.0%). All year-month intervals for the RF gain include zero, so the pattern is not statistically established.
- The data-efficiency claim that survives: an RF trained on 1-2 years is about as accurate as a climatology built from all 5-6 earlier years (+1.7% and +3.5%, intervals include zero). It matches the long climatology; it does not clearly beat it.
- The RF is unstable with respect to the training window. For 2025, adding 2022 to the training years moves the gain from +13.6% to -10.0%. The cause is not known. Do not choose training years by their effect on 2025.
- The blend is ahead of the equal-history climatology in all 24 cells (+7.8% to +25.3%) and its pooled year-month intervals exclude zero at every history length. In the folds that were not used to motivate it (2021-2023) it is similar to the RF, and its main advantage is robustness in 2025. It remains exploratory because it was proposed after seeing the Stage 6 results.

## 2026-11-04 - Stage 9: cross-check against independent soil-moisture references

Reference classes: per point, terciles of the 2016-2025 soil-moisture record (driest third = High stress, middle third = Moderate, wettest third = Low). Chance-level class accuracy is therefore 0.33. SMAP L4 is the primary reference because it is not a model input; ERA5-Land layer 1 is a model feature (`soil_moist`). The 19 points without ERA5 data were filled from the nearest point. The points fall into about 25 ERA5-Land and 29 SMAP pixels.

### Part 1: NDMI proxy label vs reference (125,601 observed point-months, 2019-2025)

| Reference         | Soil moisture lead (months) | Class accuracy | Kappa | Anomaly Spearman |
| ----------------- | --------------------------- | -------------- | ----- | ---------------- |
| SMAP root zone    | 0                           | 0.537          | 0.311 | 0.301            |
| SMAP root zone    | 1                           | 0.518          | 0.279 | 0.287            |
| SMAP root zone    | 2                           | 0.473          | 0.204 | 0.167            |
| SMAP surface      | 0                           | 0.529          | 0.300 | 0.285            |
| SMAP surface      | 1                           | 0.524          | 0.288 | 0.299            |
| SMAP surface      | 2                           | 0.481          | 0.217 | 0.192            |
| ERA5-Land layer 3 | 0                           | 0.516          | 0.283 | 0.263            |
| ERA5-Land layer 3 | 1                           | 0.515          | 0.279 | 0.197            |
| ERA5-Land layer 3 | 2                           | 0.473          | 0.211 | 0.074            |
| ERA5-Land layer 1 | 0                           | 0.445          | 0.177 | 0.195            |
| ERA5-Land layer 1 | 1                           | 0.529          | 0.301 | 0.218            |
| ERA5-Land layer 1 | 2                           | 0.511          | 0.269 | 0.116            |

Anomaly Spearman is the correlation between NDMI anomaly and soil-moisture anomaly percentile with the seasonal cycle removed.

### District-mean monthly anomalies: correlation of NDMI(t) with soil moisture k months earlier

| Reference         | k=0   | k=1   | k=2   | k=3   |
| ----------------- | ----- | ----- | ----- | ----- |
| SMAP root zone    | +0.79 | +0.53 | +0.21 | +0.14 |
| ERA5-Land layer 3 | +0.69 | +0.40 | +0.02 | -0.03 |

For comparison, ERA5-Land and SMAP agree with each other at +0.71 (root zone) and +0.59 (surface) on district-mean anomalies.

### Part 2: forecasts vs SMAP root zone, same month (2024-2025 pooled, seen points, 28,446 rows; Stage 5 RF trained on years <= 2023)

| Method                 | Class accuracy | Kappa | Anomaly Spearman |
| ---------------------- | -------------- | ----- | ---------------- |
| Observed NDMI          | 0.489          | 0.244 | 0.214            |
| Random Forest          | 0.543          | 0.325 | 0.220            |
| Blend with climatology | 0.553          | 0.334 | 0.220            |
| Climatology            | 0.531          | 0.299 | not defined      |
| Persistence            | 0.453          | 0.197 | 0.150            |

Random Forest minus climatology, class accuracy in points: +1.1 [-3.0, +6.5] (resampling year-months), +1.1 [-0.9, +3.2] (blocks). Random Forest minus persistence: +9.0 [+2.5, +15.8] and +9.0 [+7.8, +10.4].

### Reading of the results

- The NDMI-based classes agree moderately with independent soil moisture: kappa about 0.3 at point level against chance 0.0, and an anomaly correlation of about 0.3 with the seasonal cycle removed, so the agreement is not only the seasonal cycle.
- At district level, monthly NDMI anomalies track SMAP root-zone anomalies closely in the same month (r = 0.79), about as well as the two reference products agree with each other (0.71). NDMI follows regional soil moisture; at individual points the agreement is much weaker, which is expected for 20 m optical pixels compared with 9-11 km reference pixels.
- The expectation that soil moisture leads NDMI by 1-2 months was not supported for the root-zone products: agreement is strongest in the same month. The surface layers (SMAP surface, ERA5 layer 1) are similar at 0 and 1 months.
- Forecasts agree with the reference at least as well as observed NDMI does. This is because they reproduce the seasonal cycle without pixel noise, so observed NDMI is not an upper bound. The Random Forest is not clearly better than climatology on this measure and is clearly better than persistence, matching the earlier findings.
- Part 2 is descriptive. The forecast inputs (ERA5-Land soil moisture, CHIRPS rainfall) correlate with SMAP, so agreement with SMAP does not validate the optical part of the forecast. Part 1 is the cleaner evidence.

### Figures and a script note

- `stage9_lag_correlation.png`: point-level anomaly correlations by lead time. Highest at 0-1 months (about 0.30 for SMAP), lower at 2 months. These look weak next to the district-mean 0.79 because a 20 m pixel is noisy and the references cannot resolve that noise; averaging over 1,721 points removes most of it. Present the two together.
- `stage9_anomaly_series.png`: district-mean standardised anomalies of NDMI, SMAP root zone and ERA5-Land layer 3, 2019-2025. NDMI follows both references on the large swings. Monthly anomalies are autocorrelated and all three series respond to rainfall, so 0.79 shows strong agreement but not an exact value, and not independent proof that NDMI measures soil water directly.
- Suggested caption: "District-mean monthly anomalies (seasonal cycle removed, standardised). NDMI correlates 0.79 with SMAP root-zone and 0.69 with ERA5-Land layer 3 soil moisture in the same month. Months with fewer than 20% valid optical points are omitted."
- In `09_cross_check.py` the method label "actual NDMI (ceiling)" was renamed "actual NDMI (observed)", because observed NDMI is not an upper bound for agreement with the reference.

## 2026-12-10 - Stage 10: what the Random Forest relies on

`src/10_importance.py`; `results/tables/stage10_importance.csv`, `stage10_group_importance.csv`, `stage10_report.txt`; `results/figures/stage10_permutation_importance.png`, `stage10_group_importance.png`. Stage 5 Random Forest (`models/rf_reg.pkl`, target months <= 2023, hold-out points excluded) scored on 5,000 random validation rows (2024, `split_time == "val"`, training-area points, `lags_complete` and `target_valid`). The 2025 test rows are not used and nothing is retrained. Permutation: 5 shuffles per feature, seed 42. Base RMSE 0.0848, against 0.0860 in Stage 6 on all 14,792 validation rows, so the sample stands in for the full validation set.

### Top 10 by permutation (RMSE increase when the feature is shuffled)

| #   | Feature        | Group           | Impurity | Permutation |
| --- | -------------- | --------------- | -------- | ----------- |
| 1   | NDMI_fill      | optical indices | 0.313    | 0.0839      |
| 2   | rain_mm        | rain            | 0.080    | 0.0108      |
| 3   | rain_sum2      | rain            | 0.079    | 0.0102      |
| 4   | rain_sum3      | rain            | 0.123    | 0.0082      |
| 5   | rain_mm_lag1   | rain            | 0.074    | 0.0032      |
| 6   | NDVI_fill      | optical indices | 0.029    | 0.0031      |
| 7   | NDMI_fill_lag1 | optical indices | 0.032    | 0.0029      |
| 8   | month_cos      | season          | 0.019    | 0.0025      |
| 9   | NDVI_fill_lag3 | optical indices | 0.014    | 0.0021      |
| 10  | NDMI_diff1     | optical indices | 0.024    | 0.0017      |

### Groups (all features of a group shuffled together)

| Group                     | Features | RMSE increase | Share of total |
| ------------------------- | -------- | ------------- | -------------- |
| optical indices           | 13       | 0.1149        | 65.5%          |
| rain                      | 6        | 0.0526        | 30.0%          |
| season                    | 2        | 0.0036        | 2.1%           |
| radar                     | 8        | 0.0026        | 1.5%           |
| soil moisture (ERA5-Land) | 4        | 0.0018        | 1.0%           |
| quality flags             | 5        | -0.00003      | -0.02%         |

### Reading of the results

- The current month's NDMI carries almost the whole signal. Shuffling `NDMI_fill` alone raises RMSE to about 0.169, which is worse than climatology (0.0933), so the model's accuracy rests on knowing the present optical state. This is the same conclusion as the Stage 6 "without optical" ablation (-36.4%), reached without retraining.
- Grouped permutation and the retrain ablations agree on the ordering, optical > rain > everything else, but the permutation numbers are systematically larger because the fitted model cannot adapt when a column is shuffled. The gap differs by group: about 2.8x for optical, about 14x for rain and about 18x for season, against 1.9x for radar. So rainfall is heavily substitutable, the model leans on it but the remaining features can rebuild most of what it contributes. Under retraining, removing rain costs about 4% of RMSE (0.0906 against 0.0869 in Stage 6), not the 30% that the grouped share suggests. Quote the ablation figure for "how much does rainfall add", and the grouped figure for "how much does the fitted model use rainfall".
- Grouped importance exceeds the sum of the single-feature increases for both correlated groups (optical 0.115 against 0.100, rain 0.053 against 0.033). A single shuffled feature leaves its correlated partners intact and the forest compensates; shuffling the group together breaks the joint. This is the reason to read the group table and not add up the per-feature column.
- Radar, soil moisture, season and quality flags together account for under 5% of the grouped total. This matches Stage 6 (each worth 0.0001-0.0014 RMSE) and the earlier statement that soil moisture, season and quality flags add nothing measurable.
- The quality flags are actively unused: `n_s2` has impurity 0.008 but zero permutation, which is a split-count artefact and not a real dependence. The other four sit at zero. The flags did not earn a place in the feature table on this evidence.
- Negative values are noise at this scale: `rain_mm_lag2` (-0.00016) and `n_s2` (-0.00002).
- Caveats: one model, one seed, one validation year (2024), a 5,000-row sample and 5 shuffles. "Share of total" normalises the sum of the group increases; it is not a variance decomposition and the groups do not partition R2. As with Stage 5, importance describes what the model uses, not what causes stress.
- **SHAP: attempted and abandoned.** `shap` 0.54.1 was installed (clean dependency dry-run, no change to numpy, scipy, scikit-learn or pandas) and the script re-run three times on 2026-12-10. Each time the run printed the base RMSE and the `Computing SHAP values for 300 rows` banner, then the process disappeared with no traceback and no further output. The CSVs and PNGs, whose writes come after the SHAP block, were never touched, so the results above are the first run's and remain valid. A Python exception would have printed a traceback in every one of those attempts, so the cause is a native-level crash, most likely shap 0.54.1 against the scikit-learn 1.9.1 forest object, with memory exhaustion on top of the 329 MB model as the other candidate. `SHAP_ROWS` was not lowered: the crash happens while building the explainer, before the row count matters. Not pursued further, because pinning package versions for one supplementary figure is not worth disturbing an environment that produced every result in this log, and `shap` and `scikit-learn` were both installed after the models were trained.
- Do not re-run `src/10_importance.py` while `shap` is installed: it will reach this crash again. Either `python -m pip uninstall shap`, or set `NO_SHAP=1` so the script skips the block and prints the old "skipped" note. If the per-row view is ever wanted, pin `shap<=0.46` in a separate environment, or use `sklearn.inspection.PartialDependenceDisplay`, which answers the direction question (does more rain raise or lower the forecast) with no extra dependency. The report does not need SHAP: the Stage 6 ablation gives the skill contribution and the grouped permutation gives the model's reliance, which is the distinction the report actually has to make.

### Figures

- `stage10_permutation_importance.png`: top 15 features, RMSE increase with the shuffle spread as error bars. `NDMI_fill` is roughly 8x the second bar, so the axis is dominated by it.
- `stage10_group_importance.png`: the six groups on one axis, which is the readable summary for the report.

## 2026-12-12 - Stage 11: forecast export for the dashboard

`src/11_export_predictions.py`; outputs `results/tables/stage11_predictions.csv` (fact table, one row per point and forecast month for 2024-2025), `stage11_points.csv` (one row per point with longitude and latitude) and `stage11_report.txt`.

### Design

- Predictions come from the Stage 5 Random Forest (`models/rf_reg.pkl`), so every row for 2024 and 2025 is out of sample. The climatology column is the Stage 4 per-point, per-calendar-month baseline (years <= 2023).
- The table freezes the forecasts so the web side never loads the 329 MB model or the 97 MB feature table.
- Columns: `point_id`, `month` (the forecast month, `YYYY-MM`), `observed` (real NDMI, never a filled value), `rf_forecast`, `climatology`, `blend` (mean of the two), `class_pred` and `class_obs` (Low / Moderate / High stress, as text), `low_confidence`, `split` (val 2024, test 2025), `spatial_holdout`, `block_id`.
- `low_confidence` = 1 where the forecast month has under 50% valid points, or where the Random Forest and the climatology differ by more than 0.15 NDMI.
- Rows exist only where a real next-month observation exists, so 2024-07 and 2025-08 have no rows and the series is not contiguous. Empty values are blank, not -9999.
- `spatial_holdout` and `block_id` are kept so the seen and unseen rows from the report can be reproduced.

### Results of the run

32,514 scorable forecast rows from 2024-01 to 2025-12 (22 months; 2024-07 and 2025-08 have no valid target), for all 1,721 points, with 357 to 1,721 rows per month. Predicted class share of the blend: Low 38.8%, Moderate 35.8%, High 25.5%. The blend's class equals the observed class in 77.6% of rows. Low-confidence rows: 15.0% overall (validation 11.7%, test 18.5%).

| Split           | Points | Rows   | RF RMSE | Climatology RMSE | Blend RMSE | Blend vs climatology |
| --------------- | ------ | ------ | ------- | ---------------- | ---------- | -------------------- |
| Validation 2024 | seen   | 14,792 | 0.0860  | 0.0933           | 0.0795     | -14.8%               |
| Validation 2024 | unseen | 2,116  | 0.0829  | 0.0868           | 0.0743     | -14.4%               |
| Test 2025       | seen   | 13,654 | 0.0984  | 0.0971           | 0.0844     | -13.1%               |
| Test 2025       | unseen | 1,952  | 0.0847  | 0.0865           | 0.0734     | -15.1%               |

Reconciliation: row counts and the Random Forest and climatology RMSE match Stage 6 exactly; the validation blend (0.0795) matches the Stage 7 2024 fold (0.0796) within rounding. The blend is 13-15% below climatology in all four sets, including the 2025 test set where the Random Forest alone was not better than climatology. The blend is still exploratory: it was proposed after the Stage 6 results were seen.

The low-confidence share (15.0%) is higher than the roughly 10% that the disagreement threshold alone was meant to flag, because the flag also covers every row in a low-coverage month. The 2025 share (18.5%) is higher partly because 2025 has more low-coverage months.

### Low-confidence validation (added 2026-12-12, seen points, n = 28,446)

| Subset / Cause                  | Rows           | Blend RMSE      | Blend MAE       | RF RMSE         | Clim RMSE       | Class acc     |
| ------------------------------- | -------------- | --------------- | --------------- | --------------- | --------------- | ------------- |
| `low_confidence = 0`            | 23,978         | 0.0765          | 0.0580          | 0.0814          | 0.0854          | 79.7%         |
| `low_confidence = 1`            | 4,468          | 0.1061          | 0.0846          | 0.1362          | 0.1360          | 64.7%         |
| `val` unflagged / flagged       | 12,994 / 1,798 | 0.0739 / 0.1123 | 0.0560 / 0.0895 | 0.0770 / 0.1342 | 0.0838 / 0.1447 | 82.0% / 61.8% |
| `test` unflagged / flagged      | 10,984 / 2,670 | 0.0796 / 0.1016 | 0.0604 / 0.0813 | 0.0862 / 0.1376 | 0.0873 / 0.1298 | 77.0% / 66.7% |
| Trigger: low coverage only      | 1,487          | 0.0933          | 0.0731          | 0.0974          | 0.1039          | 69.5%         |
| Trigger: `\|RF - clim\| > 0.15` | 2,981          | 0.1119          | 0.0903          | 0.1519          | 0.1495          | 62.4%         |

Both triggers isolate higher-error forecasts across both splits, so the flag is retained for the dashboard.

### Still to check

- ~~Whether flagged rows really have larger error.~~ Verified 2026-12-12 (table above).
- The table holds only the forecast month. If the dashboard should show when a forecast was issued (the month before), an `issued_month` column would need to be added.

## 2026-12-12 - Postgres ingestion and report sync

- **Database (`db/schema.sql`):** Created database `kannur` and executed `psql -U postgres -d kannur -f db/schema.sql`, loading `points` (1,721 rows) and `predictions` (32,514 rows) and exposing the `district_monthly` summary view for the Node/React dashboard.
- **Report (`report/build_report.py` -> `report/Crop_Stress_Kannur_Report.docx`):** Initial DOCX was built on 2026-12-10 through Stage 10. Updated on 2026-12-12 to fix script path resolution (`ROOT = Path(__file__).resolve().parents[1]`), correct the Section 4.2 Moderate-class F1 label (per-class F1 rather than weighted F1), add Section 4.8 (Tables 8 and 9 covering Stage 11 blend performance, the `low_confidence` validation, and Postgres serving), add the non-contiguous 22-month note in Limitations, and update Appendix A. Rebuilt cleanly (`574 KB`).

## 2026-12-12 - Dashboard built (Node + React + Leaflet)

- **Stack & structure:** Local Node 22 / Express + `pg` API in `dashboard/server/` (`src/db.js`, `src/index.js`, `.env.example`) paired with a React 18 / Vite 6 / Leaflet 1.9 frontend in `dashboard/client/` (`App.jsx`, `components/KannurMap.jsx`, `components/NdmiChart.jsx`, `constants.js`, `styles.css`). `.gitignore` updated for `node_modules/`, `dist/`, and `.env` files.
- **API endpoints:** `/api/health`, `/api/summary` (reads `district_monthly`), `/api/points` (joins `points` + `predictions` for a selected month and `all`/`seen`/`unseen` hold-out filter), `/api/point/:id`, and `/api/nearest` (Haversine nearest-point lookup in SQL from any clicked or entered `(lat, lon)` coordinates).
- **UI behaviour:** Displays all 1,721 points on a canvas-rendered Leaflet map colored by `blend` (explicitly labelled **exploratory**) or `observed` stress class (`Low` / `Moderate` / `High`), dark borders on `low_confidence` points, coordinate input + click-anywhere nearest-cropland snapping (with a >2 km distance warning), 24-month SVG charts that break cleanly across cloud-empty months (`2024-07`, `2025-08`), and a `district_monthly` summary strip.
- **Verification:** `npm install` succeeded in both `dashboard/server` (85 packages) and `dashboard/client` (67 packages); `node --check` passed on server files and `vite build` succeeded (`34 modules`). Live end-to-end verification awaits creating `dashboard/server/.env` with local `PGPASSWORD`.

## 2026-12-14 - Live dashboard verified against local kannur database

- **Configuration & runtime:** Configured `dashboard/server/.env` with local `PGPASSWORD` and started the Express API (`localhost:4000`) and React/Vite frontend connected to the local PostgreSQL `kannur` database (`points` with 1,721 rows, `predictions` with 32,514 rows, and `district_monthly` view).
- **API & UI verification:** Confirmed `/api/health` (`{"ok":true,"database":"kannur"}`), `/api/summary` (2024–2025 monthly series with `2024-07` and `2025-08` omitted), and `/api/points` (`2025-12` returning 1,721 points), and verified the interactive Leaflet map, exploratory blend / stress class display, dark rings on `low_confidence` points, coordinate/point selection, 24-month SVG history charts, and `district_monthly` summary strip with clean breaks at `2024-07` and `2025-08`.

## 2026-12-15 - 2026 ingestion, `2027-01` forecast extension, and operational dashboard modes

### 2026 GEE data audit (`data/raw/kannur_monthly_2026.csv`)

- **Coverage & validity:** 20,652 rows (1,721 points × 12 months, 20 m scale, missing = `-9999`). Overall optical validity is **87.96%** (18,165 / 20,652 valid rows) with no completely empty months: `2026-06` is low-coverage at **34.51%** (594 valid points), `2026-07` is **51.31%** (883 points), `2026-08` is **83.56%** (1,438 points), and `2026-12` is **99.36%** (1,710 valid points; mid-month snapshot with `mean n_s2 ≈ 1.01`).
- **Auxiliary & radar missingness:** `soil_moist` is missing for the same 19 points in Jan–Nov 2026 and all 1,721 points in `2026-12`; Sentinel-1 `VV`/`VH` are missing for all 1,721 points in `2026-09` (filled causally from `2026-08`); CHIRPS `rain_mm` is missing for all 1,721 points in `2026-11` and `2026-12` due to GEE release lag.

### Pipeline updates (`src/03_gap_handling.py`, `src/04_features.py`, `src/11_export_predictions.py`)

- **Stage 3 (`src/03_gap_handling.py`):** Appended an unobserved `2027-01` forecast target placeholder grid (1,721 rows) and added `fill_weather_lag()` to impute trailing `2026-11`/`2026-12` missing `rain_mm` and `soil_moist` from each point's frozen `<= 2023` calendar-month mean (`weather_imputed = 1`, zero leakage).
- **Stage 4 (`src/04_features.py`):** Carried `weather_imputed` into `features.csv`; added 20,652 rows for `split_time == "other"` (18,162 scorable 2026 rows: 15,675 seen + 2,487 unseen; class mix 43.8% Low, 33.4% Moderate, 22.8% High) while leaving `train` (91,366 scorable), `val` (16,908), and `test` (15,606) unchanged. Frozen `<= 2023` Stage 5 models (`models/rf_reg.pkl`) were not retrained.
- **Stage 11 (`src/11_export_predictions.py`):** Updated `YEARS = (2024, 2025, 2026, 2027)`, exported scored `2026-01`–`2026-12` rows plus 1,721 unobserved `2027-01` forecast rows (`observed` blank/NULL), and included `weather_imputed` in `low_confidence`. Expanded `stage11_predictions.csv` to **52,397 rows across 35 months (`2024-01` to `2027-01`; `2024-07` and `2025-08` empty)**.

| Split           | Target Period   | Points | Rows   | RF RMSE | Climatology RMSE | Blend RMSE | Notes                        |
| --------------- | --------------- | ------ | ------ | ------- | ---------------- | ---------- | ---------------------------- |
| Validation 2024 | `val` (11 mos)  | seen   | 14,792 | 0.0860  | 0.0933           | 0.0795     | Unchanged                    |
| Validation 2024 | `val` (11 mos)  | unseen | 2,116  | 0.0829  | 0.0868           | 0.0743     | Unchanged                    |
| Test 2025       | `test` (11 mos) | seen   | 13,654 | 0.0984  | 0.0971           | 0.0844     | Unchanged                    |
| Test 2025       | `test` (11 mos) | unseen | 1,952  | 0.0847  | 0.0865           | 0.0734     | Unchanged                    |
| Forward 2026    | `other` (12 mos)| seen   | 15,675 | 0.0923  | 0.1009           | 0.0871     | Added (`2026-12` imputed lag)|
| Forward 2026    | `other` (12 mos)| unseen | 2,487  | 0.0869  | 0.0973           | 0.0807     | Added (`2026-12` imputed lag)|
| Future 2027-01  | `other` (1 mo)  | all    | 1,721  | —       | —                | —          | Unobserved 1-month forecast  |

### Postgres & Dashboard operational upgrade (`db/schema.sql`, `dashboard/server/`, `dashboard/client/`)

- **PostgreSQL (`db/schema.sql`):** Updated `predictions.split` to `CHECK (split IN ('val','test','other'))`, permitted `NULL` in `observed` and `class_obs` for `2027-01`, and extended the `district_monthly` view with `n_observed`, `n_obs_low`, `n_obs_moderate`, and `n_obs_high` to distinguish direct satellite stress detection from model forecasts. Reloaded `kannur` (`1,721` points, `52,397` predictions, `35` months).
- **Dashboard (`dashboard/server/src/index.js`, `dashboard/client/src/App.jsx`, `NdmiChart.jsx`):**
  - Added a **3-Mode Operational Switcher** separating **1. Current Stress Detection (`2026-12`, Observed NDMI / `class_obs`)**, **2. Future Stress Prediction (`2027-01`, 1-month-ahead Blend Forecast / `class_pred`)**, and **3. Historical Evaluation (`2024–2026`)**.
  - Added side-by-side `Current Detected (2026-12)` vs. `Future Forecast (2027-01)` point cards with projected `Δ NDMI` early-warning alerts, extended the SVG trend chart to `2027-01` (where `Observed` stops at `2026-12` and `Blend`/`Climatology` project forward), and separated the top title banner and location coordinate lookup (with quick-jump presets) into two distinct cards.

## 2026-12-25 - Bug fixes & pipeline/dashboard hardening

- **Pipeline (`src/03_gap_handling.py`, `src/11_export_predictions.py`):** Excluded `year == 2027` placeholder rows from `low_conf_month` and radar `ffill`, and stopped applying `target_low_conf` to `2027-01` future rows (now flagged `low_confidence = 1` only due to `2026-12` `weather_imputed = 1`). Re-ran Stages 3, 4, and 11 (`52,397` rows; `val`/`test`/`other` RMSEs unchanged).
- **Dashboard (`dashboard/client/src/App.jsx`, `NdmiChart.jsx`):** Fixed `spatial_holdout` fallback (`pointSeries[0]?.spatial_holdout`), added `latestObservedRow` so `current` mode cloud-gap fallbacks never mislabel `2027-01` as `"Detected"`, widened chart Y-axis to `[-0.58, 0.76]` to avoid clipping, anchored chart click targets on the first non-null series, and rebuilt `dashboard/client/dist` (`vite build`, 34 modules).
- **Legacy script compatibility (`src/verify_stage3.py`, `src/09_cross_check.py`):** Filtered `monthly_filled.csv` to `year <= raw.year.max()` in `verify_stage3.py` (all 6 checks passed) and `year <= max_ref_year` (`2025`) in `09_cross_check.py` (patched, not re-run).
- **Quick sync (`db/schema.sql`, `dashboard/server/src/index.js`, `dashboard/client/src/App.jsx`, `KannurMap.jsx`):** Reloaded Postgres `kannur` (`1,721` points, `52,397` predictions, `35` months, `0` orphans); replaced hardcoded `MISSING_MONTHS` and default `/api/points` month in `index.js` and added `spatial_holdout` to `/api/point/:id` and `/api/nearest`; replaced hardcoded point counts, month/year labels, and gap notes in `App.jsx` with values derived from `/api/summary`; removed `selectedPointId` from `KannurMap.jsx` marker-rebuild effect so clicking a point no longer recreates all 1,721 markers; syntax-checked server and rebuilt `dashboard/client/dist`.