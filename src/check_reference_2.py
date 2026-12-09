"""Second check of the reference export (ERA5-Land and SMAP).

Run from anywhere:   python src/check_reference_2.py

1. Which points have no ERA5-Land value, and are they the same 19 points as in the satellite export?
2. How many distinct ERA5-Land and SMAP pixels do the 1,721 points fall into?
3. Does era5_sm1 here match the ERA5 soil moisture in the earlier satellite export?
4. How well do ERA5-Land and SMAP agree with each other (monthly anomalies)?
"""
import glob
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]


def load(pattern):
    files = sorted(glob.glob(str(ROOT / "data" / "raw" / pattern)))
    if not files:
        raise SystemExit(f"No files match data/raw/{pattern}")
    return pd.concat([pd.read_csv(f) for f in files], ignore_index=True).replace(-9999, np.nan)


ref = load("kannur_reference_*.csv")
sat = load("kannur_monthly_*.csv")
n_pts = ref.point_id.nunique()
n_m = ref[["year", "month"]].drop_duplicates().shape[0]
print(f"{n_pts} points x {n_m} months\n")

# 1. missing ERA5 points ------------------------------------------------------------
miss = ref.groupby("point_id").era5_sm1.apply(lambda s: s.isna().mean())
perm = set(miss[miss == 1].index)
partial = int(((miss > 0) & (miss < 1)).sum())
sat_miss = sat.groupby("point_id").soil_moist.apply(lambda s: s.isna().all())
old = set(sat_miss[sat_miss].index)
pts = ref.groupby("point_id")[["lon", "lat"]].first()
print("1. ERA5-LAND GAPS")
print(f"   missing in every month: {len(perm)} points ({100 * len(perm) / n_pts:.1f}%); partly missing: {partial}")
print(f"   no ERA5 soil moisture in the earlier satellite export: {len(old)} points")
print(f"   of those also missing here: {len(old & perm)};  newly missing here: {len(perm - old)}")
if perm:
    print(f"   mean longitude of missing points {pts.loc[list(perm)].lon.mean():.3f} "
          f"vs others {pts.drop(list(perm)).lon.mean():.3f}  (coastal points have lower longitude)")
print(f"   SMAP missing: {100 * ref.smap_surface.isna().mean():.1f}% of rows")


# 2. distinct pixels ------------------------------------------------------------------
def n_cells(col):
    w = ref[ref.year == ref.year.min()].pivot(index="point_id", columns="month", values=col).dropna()
    return len(w.round(5).drop_duplicates()), len(w)


print("\n2. DISTINCT PIXELS (points with identical 12-month series share a pixel)")
for col in ("era5_sm1", "smap_surface"):
    k, n = n_cells(col)
    print(f"   {col}: about {k} distinct pixels among {n} points with data")

# 3. consistency with the earlier export -------------------------------------------------
m = ref.merge(sat[["point_id", "year", "month", "soil_moist"]], on=["point_id", "year", "month"])
m = m.dropna(subset=["era5_sm1", "soil_moist"])
d = (m.era5_sm1 - m.soil_moist).abs()
print("\n3. era5_sm1 (this export) vs soil_moist (earlier satellite export), same dataset and band")
print(f"   rows compared {len(m):,};  correlation {m.era5_sm1.corr(m.soil_moist):.3f};  "
      f"mean absolute difference {d.mean():.4f};  share within 0.005: {(d < 0.005).mean():.1%}")
print("   (a large difference means the two exports sampled different pixels)")


# 4. ERA5-Land vs SMAP agreement ---------------------------------------------------------
def anomalies(col):
    w = ref.pivot_table(index="point_id", columns=["year", "month"], values=col)
    cm = w.T.groupby(level=1).transform("mean").T
    return w - cm


print("\n4. AGREEMENT BETWEEN ERA5-LAND AND SMAP (monthly anomalies, calendar-month means removed)")
for c1, c2 in (("era5_sm1", "smap_surface"), ("era5_sm3", "smap_rootzone")):
    a, b = anomalies(c1).align(anomalies(c2), join="inner", axis=0)
    ok = (a.notna().all(axis=1) & b.notna().all(axis=1)).values
    A = a.values[ok] - a.values[ok].mean(1, keepdims=True)
    B = b.values[ok] - b.values[ok].mean(1, keepdims=True)
    r = (A * B).sum(1) / np.sqrt((A ** 2).sum(1) * (B ** 2).sum(1))
    print(f"   {c1} vs {c2}: district-mean correlation {a.mean().corr(b.mean()):.2f};  "
          f"per-point correlation median {np.median(r):.2f} (range {r.min():.2f} to {r.max():.2f})")
print("   Low agreement between the two references means a cross-check against either one is ambiguous.")
