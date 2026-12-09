import pandas as pd, numpy as np, glob

files = sorted(glob.glob("data/raw/kannur_reference_*.csv"))
print("files:", [f[-8:-4] for f in files])
df = pd.concat([pd.read_csv(f) for f in files], ignore_index=True)
df = df.replace(-9999, np.nan)
print("shape:", df.shape, " points:", df.point_id.nunique(),
      " (expect", 1721 * 12 * len(files), "rows)")
cols = [c for c in df.columns if c.startswith(("era5", "smap"))]
print("\nfraction missing:\n", df[cols].isna().mean().round(3))
print("\nmin / median / max:\n", df[cols].describe().loc[["min", "50%", "max"]].round(3).T)
print("\nmonthly means:\n", df.groupby("month")[["era5_sm1", "era5_sm3", "smap_surface", "smap_rootzone"]].mean().round(3))