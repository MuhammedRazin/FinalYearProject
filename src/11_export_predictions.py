"""Stage 11: export per-point, per-month forecasts as a flat table for the web stack.

Run from the repo root, after 05_train.py:
    python src/11_export_predictions.py > results/tables/stage11_report.txt

Why this stage exists
  The Python side owns the model; the React/Node/Postgres side must never load a 329 MB
  pickle or a 97 MB feature table. This stage freezes the forecasts into one tidy table
  that can be COPY'd straight into Postgres, served by Node, and read by React.

Outputs
  results/tables/stage11_predictions.csv   one row per point-month (the fact table)
  results/tables/stage11_points.csv        one row per point (the dimension table)

Columns in stage11_predictions.csv
  point_id            integer key, joins to stage11_points.csv
  month               'YYYY-MM', the month being *forecast* (t+1)
  observed            real NDMI for that month (never a filled value; blank for future target)
  rf_forecast         Random Forest prediction
  climatology         per-point, per-calendar-month climatology baseline
  blend               mean of the two, the exploratory forecaster
  class_pred          'Low' / 'Moderate' / 'High' from the blend
  class_obs           same, from the observation (blank when observed is NULL)
  low_confidence      1 where the target month is flagged low confidence, weather inputs were
                      imputed, or where the model and climatology differ by > DISAGREE_THRESHOLD
  split               'val' (2024), 'test' (2025), or 'other' (2026+)
  spatial_holdout     1 for the 224 points excluded from training; filter this to reproduce
                      the report's "unseen" rows, or exclude it to reproduce the "seen" rows
  block_id            the 0.1-degree block the point falls in, for block-level resampling

Notes for the loader
  - Class labels are written as text, not 0/1/2, so the API and the UI need no lookup table.
  - Empty forecast/observation values are left blank rather than -9999, so Postgres NULL is unambiguous.
  - Rounding to 4 decimals is applied to NDMI columns; that is well below model resolution.
  - Two months in the range have no rows at all (2024-07, 2025-08): no valid target NDMI.
    Consumers must not assume a contiguous monthly series.
"""
import json
from pathlib import Path

import joblib
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
P = ROOT / "data" / "processed"
TAB = ROOT / "results" / "tables"

YEARS = (2024, 2025, 2026, 2027)
DISAGREE_THRESHOLD = 0.15   # NDMI units. The observed |RF - climatology| distribution has median
                            # 0.053 and 90th percentile 0.151, so 0.05 flags half the table and
                            # carries no information. 0.15 flags the most uncertain ~10%.
CHUNK = 20_000              # rows per prediction batch, keeps memory flat

CLASS_NAMES = {0: "Low", 1: "Moderate", 2: "High"}


def class_id(v):
    """Same thresholds as target_class_proxy: <0 High(2), 0-0.2 Moderate(1), >=0.2 Low(0)."""
    return np.where(v < 0, 2, np.where(v < 0.2, 1, 0))


def rmse(a, b):
    return float(np.sqrt(np.mean((a - b) ** 2)))


def mae(a, b):
    return float(np.mean(np.abs(a - b)))


def _print_group_metrics(label, g):
    """Print RMSE, MAE, and class accuracy for one subset."""
    acc = (g.class_pred == g.class_obs).mean() * 100
    print(f"  {label:20s} n={len(g):6,}  "
          f"blend {rmse(g.observed, g.blend):.4f} (MAE {mae(g.observed, g.blend):.4f})  "
          f"RF {rmse(g.observed, g.rf_forecast):.4f}  "
          f"clim {rmse(g.observed, g.climatology):.4f}  "
          f"acc {acc:5.1f}%")


def main():
    feats = json.loads((P / "feature_list.json").read_text())["features"]
    rf = joblib.load(ROOT / "models" / "rf_reg.pkl")
    print(f"model: {getattr(rf, 'n_estimators', '?')} trees, {len(feats)} features")

    d = pd.read_csv(P / "features.csv")
    n_all = len(d)
    is_scored = d.target_valid.eq(1) & d.target_NDMI.notna()
    is_future = d.target_year.eq(2027) & d.target_month.eq(1)
    d = d[
        d.lags_complete.eq(1)
        & d.target_year.isin(YEARS)
        & (is_scored | is_future)
        & d[feats].notna().all(axis=1)
    ].copy()
    d = d.sort_values(["point_id", "target_year", "target_month"]).reset_index(drop=True)
    print(f"exported rows in {YEARS[0]}-{YEARS[-1]}: {len(d):,} of {n_all:,} "
          f"({d.point_id.nunique():,} points)")

    # --- predict in chunks so memory stays flat ---
    pred = np.empty(len(d), dtype=float)
    for i in range(0, len(d), CHUNK):
        X = d.iloc[i:i + CHUNK][feats].to_numpy(dtype=float)
        pred[i:i + CHUNK] = rf.predict(X)
    print(f"predicted {len(d):,} rows")

    # --- fact table ---
    out = pd.DataFrame({
        "point_id": d.point_id.to_numpy().astype(int),
        "month": (d.target_year.astype(int).astype(str) + "-"
                  + d.target_month.astype(int).astype(str).str.zfill(2)),
        "observed": d.target_NDMI.to_numpy(),
        "rf_forecast": pred,
        "climatology": d.base_clim.to_numpy(),
    })
    out["blend"] = (out.rf_forecast + out.climatology) / 2.0
    obs_arr = out.observed.to_numpy()
    out["class_pred"] = pd.Series(class_id(out.blend.to_numpy()), dtype="int64").map(CLASS_NAMES)
    out["class_obs"] = np.where(
        np.isnan(obs_arr),
        "",
        pd.Series(class_id(obs_arr), dtype="int64").map(CLASS_NAMES),
    )
    w_imp = d["weather_imputed"].fillna(0).to_numpy().astype(int) if "weather_imputed" in d.columns else 0
    tgt_lc = np.where(is_future.loc[d.index].to_numpy(), 0, d.target_low_conf.fillna(0).to_numpy().astype(int))
    out["low_confidence"] = (
        tgt_lc
        | w_imp
        | ((out.rf_forecast - out.climatology).abs() > DISAGREE_THRESHOLD).astype(int)
    )
    out["split"] = d.split_time.to_numpy()
    # carried through so the table can reproduce the report's "seen" and "unseen" rows; without
    # this the two populations are indistinguishable downstream and RMSE will not reconcile
    # with Table 1 of the report (which excludes the 224 spatial hold-out points).
    out["spatial_holdout"] = d.spatial_holdout.to_numpy().astype(int)
    out["block_id"] = d.block_id.to_numpy()
    for c in ("observed", "rf_forecast", "climatology", "blend"):
        out[c] = out[c].round(4)
    out = out[["point_id", "month", "observed", "rf_forecast", "climatology", "blend",
               "class_pred", "class_obs", "low_confidence", "split",
               "spatial_holdout", "block_id"]]

    # --- point dimension ---
    pts = (d[["point_id", "lon", "lat"]]
           .drop_duplicates("point_id")
           .sort_values("point_id")
           .reset_index(drop=True))
    pts["lon"] = pts.lon.round(6)
    pts["lat"] = pts.lat.round(6)

    TAB.mkdir(parents=True, exist_ok=True)
    f_fact, f_pts = TAB / "stage11_predictions.csv", TAB / "stage11_points.csv"
    out.to_csv(f_fact, index=False)
    pts.to_csv(f_pts, index=False)

    # --- summary, for the report and the log ---
    print(f"\nwrote {f_fact}  ({f_fact.stat().st_size/1024/1024:.1f} MB, {len(out):,} rows)")
    print(f"wrote {f_pts}  ({f_pts.stat().st_size/1024:.0f} KB, {len(pts):,} rows)")

    print(f"\nmonths covered: {out.month.nunique()}  ({out.month.min()} to {out.month.max()})")
    print(f"rows per month: {out.groupby('month').size().min():,} to "
          f"{out.groupby('month').size().max():,}")
    all_months = sorted(set(out.month) | {f"{y}-{m:02d}" for y in (2024, 2025, 2026) for m in range(1, 13)})
    missing = [m for m in all_months if m not in set(out.month)]
    print(f"months with no rows: {missing if missing else 'none'}")

    print("\nforecast class distribution (blend), %:")
    share = (out.class_pred.value_counts(normalize=True).reindex(["Low", "Moderate", "High"]) * 100)
    print(share.round(1).to_string())

    scored = out[out.observed.notna()].copy()
    print("\nclass agreement between forecast and observation (scored rows), %:")
    print(f"  exact agreement: {(scored.class_pred == scored.class_obs).mean()*100:.1f}")
    print(f"\nlow-confidence rows (all exported): {out.low_confidence.mean()*100:.1f}%  "
          f"(threshold {DISAGREE_THRESHOLD} NDMI)")

    print("\nsplit breakdown:")
    print(out.groupby("split").agg(rows=("point_id", "size"),
                                   months=("month", "nunique"),
                                   low_conf_pct=("low_confidence", lambda s: round(s.mean()*100, 1))
                                   ).to_string())

    # These reproduce Table 1 of the report: seen = spatial_holdout 0, unseen = 1.
    print("\nRMSE by split and hold-out status (scored rows; seen rows reproduce report Table 1):")
    for (split, ho), g in scored.groupby(["split", "spatial_holdout"]):
        label = "unseen" if ho else "seen"
        print(f"  {split:5s} {label:6s} n={len(g):6,}  "
              f"RF {rmse(g.observed, g.rf_forecast):.4f}  "
              f"clim {rmse(g.observed, g.climatology):.4f}  "
              f"blend {rmse(g.observed, g.blend):.4f}")
    # Validate low_confidence flag on seen points (does it isolate larger errors?).
    seen = scored[scored.spatial_holdout == 0].copy()
    print("\nlow_confidence validation (scored seen points, spatial_holdout=0):")
    for lc, g in seen.groupby("low_confidence"):
        _print_group_metrics(f"low_conf={lc}", g)

    print("\nlow_confidence by split (scored seen points):")
    for (split, lc), g in seen.groupby(["split", "low_confidence"]):
        _print_group_metrics(f"{split} low_conf={lc}", g)

    disagree = (seen.rf_forecast - seen.climatology).abs() > DISAGREE_THRESHOLD
    seen["cause"] = np.where(
        seen.low_confidence == 0, "unflagged",
        np.where(disagree, f"disagree>{DISAGREE_THRESHOLD}", "low_cov_only"),
    )
    print("\nlow_confidence by trigger cause (scored seen points):")
    for cause in ("unflagged", "low_cov_only", f"disagree>{DISAGREE_THRESHOLD}"):
        g = seen[seen.cause == cause]
        if len(g):
            _print_group_metrics(cause, g)

    print("\n[DONE] load stage11_predictions.csv and stage11_points.csv into Postgres next.")


if __name__ == "__main__":
    main()