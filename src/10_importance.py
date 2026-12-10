"""Stage 10: what does the Random Forest rely on? (permutation, grouped permutation, SHAP)

Run from the repo root (after 05_train.py):   python src/10_importance.py

Uses the Stage 5 Random Forest (trained on years <= 2023, hold-out points excluded) and the
2024 validation rows of the training-area points. The 2025 test rows are not used.

Three views
  1. Permutation importance per feature: how much the RMSE rises when one feature is shuffled.
  2. Grouped permutation importance: the same, shuffling a whole group together (rain, optical,
     soil moisture, radar, season, quality flags). Groups are more reliable than single features
     because correlated features share credit (for example rain_mm, rain_sum2, rain_sum3).
  3. SHAP values on a sample of 300 rows (only if the `shap` package is installed; otherwise skipped).
     Exact SHAP on a 300-tree forest is slow. Use SHAP_ROWS=100 for a quick run, NO_SHAP=1 to skip.

Importance describes what the model uses. It does not show what causes stress.
"""
import json
import os
import warnings
from pathlib import Path

import joblib
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

warnings.filterwarnings("ignore")
ROOT = Path(__file__).resolve().parents[1]
SEED, N_ROWS, N_REPEATS = 42, 5000, 5
N_SHAP = int(os.environ.get("SHAP_ROWS", 300))   # exact SHAP on a 300-tree forest is slow; raise only if you have time


def rmse(y, p):
    return float(np.sqrt(np.mean((y - p) ** 2)))


def group_of(f):
    if f.startswith("rain"):
        return "rain"
    if f.startswith(("NDMI", "NDVI", "NDWI")):
        return "optical indices"
    if f.startswith("soil_moist"):
        return "soil moisture (ERA5-Land)"
    if f.startswith(("VV", "VH")):
        return "radar"
    if f.startswith("month_"):
        return "season"
    return "quality flags"          # optical_valid, months_since_obs, n_s2, low_conf_month, district_gap


def main():
    P = ROOT / "data" / "processed"
    tab, fig = ROOT / "results" / "tables", ROOT / "results" / "figures"
    tab.mkdir(parents=True, exist_ok=True)
    fig.mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng(SEED)

    feat = pd.read_csv(P / "features.csv")
    feats = json.loads((P / "feature_list.json").read_text())["features"]
    rf = joblib.load(ROOT / "models" / "rf_reg.pkl")
    d = feat[(feat.lags_complete == 1) & (feat.target_valid == 1) & (feat.spatial_holdout == 0)
             & (feat.split_time == "val")].dropna(subset=["target_NDMI"])
    s = d.sample(min(N_ROWS, len(d)), random_state=SEED)
    X, y = s[feats].values.astype(float), s.target_NDMI.values
    base = rmse(y, rf.predict(X))
    print(f"Random Forest on {len(s):,} validation rows (2024, training-area points): RMSE {base:.4f}")

    # 1. per-feature permutation
    imp = np.zeros((len(feats), N_REPEATS))
    for j in range(len(feats)):
        for r in range(N_REPEATS):
            Xp = X.copy()
            Xp[:, j] = rng.permutation(Xp[:, j])
            imp[j, r] = rmse(y, rf.predict(Xp)) - base
    out = pd.DataFrame({"feature": feats, "group": [group_of(f) for f in feats],
                        "impurity_importance": rf.feature_importances_,
                        "permutation_rmse_increase": imp.mean(1), "permutation_std": imp.std(1)})

    # 2. grouped permutation
    groups = {}
    for j, f in enumerate(feats):
        groups.setdefault(group_of(f), []).append(j)
    rows = []
    for g, cols in groups.items():
        inc = []
        for r in range(N_REPEATS):
            Xp = X.copy()
            Xp[:, cols] = Xp[rng.permutation(len(Xp))][:, cols]      # shuffle the whole group together
            inc.append(rmse(y, rf.predict(Xp)) - base)
        rows.append(dict(group=g, n_features=len(cols), rmse_increase=np.mean(inc), std=np.std(inc)))
    grp = pd.DataFrame(rows).sort_values("rmse_increase", ascending=False)

    # 3. SHAP (optional)
    shap_note = "skipped (package `shap` not installed or disabled)"
    shap = None
    if not os.environ.get("NO_SHAP"):
        try:
            import shap
        except Exception:
            shap = None
    if shap is not None:
        ss = s.sample(min(N_SHAP, len(s)), random_state=SEED)
        Xs = ss[feats].values.astype(float)
        print(f"Computing SHAP values for {len(ss):,} rows. On a large forest this can take 5-30 minutes; "
              "set SHAP_ROWS=100 for a quicker run or NO_SHAP=1 to skip.")
        sv = shap.TreeExplainer(rf).shap_values(Xs, check_additivity=False)
        out["mean_abs_shap"] = np.abs(sv).mean(0)
        grp = grp.merge(pd.DataFrame({"group": [group_of(f) for f in feats],
                                      "a": np.abs(sv).mean(0)}).groupby("group").a.sum()
                        .rename("sum_mean_abs_shap").reset_index(), on="group")
        plt.figure()
        shap.summary_plot(sv, pd.DataFrame(Xs, columns=feats), max_display=15, show=False)
        plt.tight_layout()
        plt.savefig(fig / "stage10_shap_summary.png", dpi=200, bbox_inches="tight")
        plt.close()
        shap_note = "computed (figure: stage10_shap_summary.png)"

    out = out.sort_values("permutation_rmse_increase", ascending=False)
    out.round(5).to_csv(tab / "stage10_importance.csv", index=False)
    grp.round(5).to_csv(tab / "stage10_group_importance.csv", index=False)

    pd.set_option("display.width", 200)
    print("\nTOP 15 FEATURES (permutation: RMSE increase when the feature is shuffled)")
    print(out.head(15).round(4).to_string(index=False))
    tot = grp.rmse_increase.sum()
    grp["share_of_total_%"] = 100 * grp.rmse_increase / tot
    print("\nGROUPS (all features of a group shuffled together)")
    print(grp.round(4).to_string(index=False))
    print(f"\nSHAP: {shap_note}")

    # figures
    top = out.head(15).iloc[::-1]
    f1, ax = plt.subplots(figsize=(7, 5))
    ax.barh(top.feature, top.permutation_rmse_increase, xerr=top.permutation_std, color="#4a90d9")
    ax.set_xlabel("increase in RMSE when shuffled")
    ax.set_title("Permutation importance (top 15 features)")
    f1.tight_layout()
    f1.savefig(fig / "stage10_permutation_importance.png", dpi=200)
    plt.close(f1)
    g2 = grp.iloc[::-1]
    f2, ax = plt.subplots(figsize=(7, 3.8))
    ax.barh(g2.group, g2.rmse_increase, xerr=g2["std"], color="#e08a3c")
    ax.set_xlabel("increase in RMSE when the whole group is shuffled")
    ax.set_title("Grouped permutation importance")
    f2.tight_layout()
    f2.savefig(fig / "stage10_group_importance.png", dpi=200)
    plt.close(f2)
    print("\n[DONE] tables: results/tables/stage10_*.csv   figures: results/figures/stage10_*.png")
    print("Read this as 'what the model uses', not 'what causes stress'. Compare the groups with the Stage 6 ablations.")


if __name__ == "__main__":
    main()
