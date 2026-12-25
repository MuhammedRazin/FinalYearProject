"""Stage 9: cross-check against independent soil-moisture references (SMAP L4, ERA5-Land).

Run from the repo root (after the reference CSVs are in data/raw/):
    python src/09_cross_check.py

Reference classes (per point, 2016-2025, 120 months)
  * absolute class: the lowest third of a point's soil-moisture record = High stress (2),
    the middle third = Moderate (1), the top third = Low stress (0). Includes the seasonal cycle,
    so it is the closest analogue of the NDMI-threshold classes.
  * anomaly percentile: rank within the same calendar month across the 10 years (seasonality removed).

PART 1  Does the NDMI-based proxy label agree with the independent reference?
        Observed point-months 2019-2025; soil moisture lagged by 0, 1, 2 months.
PART 2  Do the forecasts agree with the reference as well as the real next-month NDMI does?
        2024 (validation) and 2025 (test) rows, seen points, Stage 5 Random Forest (trained <= 2023).
        This is a descriptive check. It is not used to select or tune anything.

IMPORTANT
  * SMAP is not a model input, so it is the primary independent reference.
  * ERA5-Land layer-1 soil moisture IS a model feature (soil_moist), so agreement with ERA5 is
    partly built in. Read ERA5 results as secondary.
  * The two reference products agree only moderately with each other (anomaly correlation 0.6-0.7),
    which caps how well anything can agree with either of them.
  * The points fall into only about 25-29 reference pixels. Intervals resample year-months and blocks.
  * The 19 points without ERA5 data are filled from the nearest point (as in Stage 3).
"""
import glob
import json
import warnings
from pathlib import Path

import joblib
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy.spatial import cKDTree
from sklearn.metrics import cohen_kappa_score

warnings.filterwarnings("ignore")
ROOT = Path(__file__).resolve().parents[1]
SEED, N_BOOT = 42, 1000
REFS = {"smap_rootzone": "yes", "smap_surface": "yes", "era5_sm3": "partly", "era5_sm1": "partly"}
LAGS_P1, LAGS_P2 = (0, 1, 2), (0, 1)


def ndmi_class(v):
    v = np.asarray(v, dtype=float)
    return np.where(np.isnan(v), np.nan, np.where(v < 0, 2, np.where(v < 0.2, 1, 0)))


def load_reference():
    files = sorted(glob.glob(str(ROOT / "data" / "raw" / "kannur_reference_*.csv")))
    if not files:
        raise SystemExit("No data/raw/kannur_reference_*.csv files found")
    ref = pd.concat([pd.read_csv(f) for f in files], ignore_index=True).replace(-9999, np.nan)
    pids = np.sort(ref.point_id.unique())
    xy = ref.groupby("point_id")[["lon", "lat"]].first().loc[pids].values
    mats = {}
    for c in REFS:
        M = ref.pivot(index="point_id", columns=["year", "month"], values=c).loc[pids].sort_index(axis=1)
        gaps = M.isna().all(axis=1).values
        if gaps.any():
            _, nn = cKDTree(xy[~gaps]).query(xy[gaps])
            M.iloc[np.where(gaps)[0]] = M.iloc[np.where(~gaps)[0][nn]].values
            print(f"  {c}: {int(gaps.sum())} points without data filled from the nearest point")
        mats[c] = M
    return pids, mats


def reference_products(M):
    pct = M.rank(axis=1, pct=True)
    cls = np.where(pct <= 1 / 3, 2.0, np.where(pct > 2 / 3, 0.0, 1.0))
    anom_pct = pd.DataFrame(index=M.index, columns=M.columns, dtype=float)
    for m in range(1, 13):
        cols = [c for c in M.columns if c[1] == m]
        anom_pct[cols] = M[cols].rank(axis=1, pct=True)
    return cls, anom_pct.values - 0.5


def spearman(a, b):
    return float(pd.Series(a).corr(pd.Series(b), method="spearman"))


def kappa(a, b):
    return float(cohen_kappa_score(a.astype(int), b.astype(int)))


def cluster_diff(keys, a, b, rng):
    t = pd.DataFrame({"k": keys, "a": a, "b": b, "n": 1.0}).groupby("k").sum()
    idx = rng.integers(0, len(t), size=(N_BOOT, len(t)))
    v = 100 * (t.a.values[idx].sum(1) - t.b.values[idx].sum(1)) / t.n.values[idx].sum(1)
    lo, mid, hi = np.percentile(v, [2.5, 50, 97.5])
    return f"{mid:+.1f} [{lo:+.1f}, {hi:+.1f}]"


def main():
    tab = ROOT / "results" / "tables"
    fig = ROOT / "results" / "figures"
    tab.mkdir(parents=True, exist_ok=True)
    fig.mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng(SEED)
    P = ROOT / "data" / "processed"

    print("LOADING")
    pids, mats = load_reference()
    ref_cols = list(next(iter(mats.values())).columns)
    col_pos = {c: j for j, c in enumerate(ref_cols)}
    products = {c: reference_products(M) for c, M in mats.items()}

    pro = pd.read_csv(P / "monthly_filled.csv", usecols=["point_id", "year", "month", "NDMI", "optical_valid"])
    max_ref_year = max(y for y, _ in ref_cols)
    pro = pro[pro.year <= max_ref_year]
    Nm = pro.pivot(index="point_id", columns=["year", "month"], values="NDMI").loc[pids].sort_index(axis=1)
    Vm = pro.pivot(index="point_id", columns=["year", "month"], values="optical_valid").loc[pids].sort_index(axis=1)
    N = Nm.values
    ncols = list(Nm.columns)
    pos = np.array([col_pos[c] for c in ncols])
    Ncls = ndmi_class(N)
    Nanom = N.copy()
    for m in range(1, 13):
        idx = [j for j, c in enumerate(ncols) if c[1] == m]
        Nanom[:, idx] = N[:, idx] - np.nanmean(N[:, idx], axis=1, keepdims=True)

    # ---------- PART 1 ----------
    rows = []
    for name, flag in REFS.items():
        cls, apct = products[name]
        for k in LAGS_P1:
            rc, ra = cls[:, pos - k], apct[:, pos - k]
            ok = ~np.isnan(Ncls) & ~np.isnan(rc)
            ok2 = ~np.isnan(Nanom)
            rows.append(dict(reference=name, independent_of_model_inputs=flag, soil_moisture_lag_months=k,
                             n=int(ok.sum()), class_accuracy=float((Ncls[ok] == rc[ok]).mean()),
                             kappa=kappa(Ncls[ok], rc[ok]),
                             anomaly_spearman=spearman(Nanom[ok2], ra[ok2])))
    p1 = pd.DataFrame(rows)
    p1.round(3).to_csv(tab / "stage9_proxy_vs_reference.csv", index=False)
    print("\nPART 1: NDMI PROXY LABEL vs INDEPENDENT REFERENCE (observed point-months 2019-2025)")
    print("  class_accuracy and kappa: NDMI class vs soil-moisture class (chance level accuracy is 0.33)")
    print("  anomaly_spearman: NDMI anomaly vs soil-moisture anomaly percentile, seasonality removed")
    print(p1.round(3).to_string(index=False))

    # district-mean monthly series
    vfrac = np.nanmean(Vm.values, axis=0)
    dn = np.nanmean(Nanom, axis=0)
    dn[vfrac < 0.2] = np.nan
    ser = {}
    for name in ("smap_rootzone", "era5_sm3"):
        M = mats[name].values[:, pos]
        A = M.copy()
        for m in range(1, 13):
            idx = [j for j, c in enumerate(ncols) if c[1] == m]
            A[:, idx] = M[:, idx] - M[:, idx].mean(1, keepdims=True)
        ser[name] = A.mean(0)
    print("\nDISTRICT-MEAN MONTHLY ANOMALIES: correlation of NDMI(t) with soil moisture k months earlier")
    for name, s in ser.items():
        out = []
        for k in range(0, 4):
            sk = np.roll(s, k)
            sk[:k] = np.nan
            ok = ~np.isnan(dn) & ~np.isnan(sk)
            out.append(f"k={k}: {np.corrcoef(dn[ok], sk[ok])[0, 1]:+.2f}")
        print(f"  {name:14s} " + "   ".join(out))

    # ---------- PART 2 ----------
    feat = pd.read_csv(P / "features.csv")
    feats = json.loads((P / "feature_list.json").read_text())["features"]
    d = feat[(feat.lags_complete == 1) & (feat.target_valid == 1) & (feat.spatial_holdout == 0)
             & feat.split_time.isin(["val", "test"])].dropna(subset=["target_NDMI", "base_clim", "base_persistence"]).copy()
    rf = joblib.load(ROOT / "models" / "rf_reg.pkl")
    d["pred_RF"] = rf.predict(d[feats].values.astype(float))
    d["pred_blend"] = 0.5 * d.pred_RF + 0.5 * d.base_clim
    methods = {"actual NDMI (observed)": "target_NDMI", "RandomForest": "pred_RF", "blend_RF_clim": "pred_blend",
               "climatology": "base_clim", "persistence": "base_persistence"}
    prow = pd.Series(np.arange(len(pids)), index=pids)
    r = prow.loc[d.point_id].values
    tpos = np.array([col_pos[(y, m)] for y, m in zip(d.target_year, d.target_month)])
    ym = (d.target_year * 100 + d.target_month).values
    groups = {"val 2024": d.split_time.values == "val", "test 2025": d.split_time.values == "test",
              "both": np.ones(len(d), bool)}

    rows, cirows = [], []
    for name, flag in REFS.items():
        cls, apct = products[name]
        for k in LAGS_P2:
            rc, ra = cls[r, tpos - k], apct[r, tpos - k]
            correct = {}
            for mname, col in methods.items():
                pc = ndmi_class(d[col].values)
                correct[mname] = (pc == rc).astype(float)
                anom = d[col].values - d.base_clim.values
                for g, mask in groups.items():
                    rows.append(dict(reference=name, independent_of_model_inputs=flag, soil_moisture_lag_months=k,
                                     split=g, method=mname, n=int(mask.sum()),
                                     class_accuracy=float(correct[mname][mask].mean()),
                                     kappa=kappa(pc[mask], rc[mask]),
                                     anomaly_spearman=spearman(anom[mask], ra[mask]) if mname not in ("climatology",) else np.nan))
            for other in ("climatology", "persistence"):
                for key, kv in (("year-month", ym), ("block", d.block_id.values)):
                    cirows.append(dict(reference=name, lag=k, comparison=f"RandomForest - {other}",
                                       resample=key, accuracy_diff_points=cluster_diff(
                                           kv, correct["RandomForest"], correct[other], rng)))
    p2 = pd.DataFrame(rows)
    p2.round(3).to_csv(tab / "stage9_forecast_vs_reference.csv", index=False)
    ci = pd.DataFrame(cirows)
    ci.to_csv(tab / "stage9_forecast_ci.csv", index=False)

    print("\nPART 2: FORECASTS vs REFERENCE (seen points, scorable rows, Stage 5 RF trained on years <= 2023)")
    for name in ("smap_rootzone", "era5_sm3"):
        for k in LAGS_P2:
            sub = p2[(p2.reference == name) & (p2.soil_moisture_lag_months == k) & (p2.split == "both")]
            print(f"\n  reference {name} (independent of model inputs: {REFS[name]}), soil moisture {k} month(s) before the target month")
            print(sub[["method", "n", "class_accuracy", "kappa", "anomaly_spearman"]].round(3).to_string(index=False))
    print("\n  RF minus baseline, class accuracy in points, median [95% interval] (SMAP root zone, lag 0):")
    print(ci[(ci.reference == "smap_rootzone") & (ci.lag == 0)].to_string(index=False))
    print("  Intervals that include zero mean no clear difference.")

    # ---------- figures ----------
    f1, ax = plt.subplots(figsize=(7, 4.2))
    w = 0.2
    for i, name in enumerate(REFS):
        s = p1[p1.reference == name].anomaly_spearman.values
        ax.bar(np.arange(len(LAGS_P1)) + (i - 1.5) * w, s, w, label=name)
    ax.set_xticks(range(len(LAGS_P1)), [f"{k}" for k in LAGS_P1])
    ax.set_xlabel("months soil moisture leads NDMI")
    ax.set_ylabel("Spearman correlation of anomalies")
    ax.set_title("Does NDMI track soil moisture beyond the seasonal cycle?")
    ax.legend(fontsize=8)
    f1.tight_layout()
    f1.savefig(fig / "stage9_lag_correlation.png", dpi=200)
    plt.close(f1)

    f2, ax = plt.subplots(figsize=(11, 4))
    x = np.arange(len(ncols))
    z = lambda s: (s - np.nanmean(s)) / np.nanstd(s)
    ax.plot(x, z(dn), "o-", ms=3, label="NDMI anomaly (district mean, months with >=20% valid points)")
    ax.plot(x, z(ser["smap_rootzone"]), "-", label="SMAP root-zone anomaly")
    ax.plot(x, z(ser["era5_sm3"]), "-", label="ERA5-Land layer 3 anomaly")
    ax.axhline(0, color="grey", lw=0.5)
    ax.set_xticks(x[::6], [f"{y}-{m:02d}" for y, m in ncols][::6], rotation=45, fontsize=8)
    ax.set_ylabel("standardised anomaly")
    ax.set_title("District-mean monthly anomalies")
    ax.legend(fontsize=8)
    f2.tight_layout()
    f2.savefig(fig / "stage9_anomaly_series.png", dpi=200)
    plt.close(f2)
    print("\n[DONE] tables: results/tables/stage9_*.csv   figures: results/figures/stage9_*.png")


if __name__ == "__main__":
    main()