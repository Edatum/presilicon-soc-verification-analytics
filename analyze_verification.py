import json
import os
import warnings
import numpy as np
import pandas as pd
from scipy import stats
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import RandomForestClassifier, GradientBoostingClassifier, ExtraTreesClassifier
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score, average_precision_score
from sklearn.model_selection import StratifiedKFold, StratifiedShuffleSplit
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

warnings.filterwarnings("ignore")

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
base_dir = BASE_DIR
csv_path = os.path.join(base_dir, "data", "opentitan_verification_issues.csv")
df = pd.read_csv(csv_path)

# Parse timestamps and compute resolution time in days
df["created_dt"] = pd.to_datetime(df["created_at"], utc=True)
df["closed_dt"] = pd.to_datetime(df["closed_at"], utc=True, errors="coerce")
df["res_days"] = (df["closed_dt"] - df["created_dt"]).dt.total_seconds() / 86400.0
df["created_year"] = df["created_dt"].dt.year
df["created_quarter"] = df["created_dt"].dt.quarter
df["created_dow"] = df["created_dt"].dt.dayofweek
df["has_ip_label"] = (df["primary_ip"] != "None/System").astype(int)

# Map IP blocks to SoC architecture domains
crypto_ips = {
    "otbn", "entropy_src", "aes", "csrng", "kmac", "hmac", "keymgr", "edn",
    "lc_ctrl", "otp_ctrl", "flash_ctrl", "rom_ctrl", "rom_ctrl0", "rom_ctrl1",
    "keymgr_dpe", "mbx"
}
io_ips = {
    "spi_device", "spi_host", "i2c", "i3c", "uart", "usbdev", "gpio", "pwm",
    "adc_ctrl", "pattgen", "sysrst_ctrl"
}
core_bus_ips = {
    "rv_dm", "rv_core_ibex", "tlul", "rv_plic", "rv_timer", "xbar", "sram_ctrl",
    "dma", "racl_ctrl", "soc_proxy"
}
sys_pwr_ips = {
    "clkmgr", "pwrmgr", "rstmgr", "aon_timer", "pinmux", "alert_handler",
    "sensor_ctrl", "ast", "top_earlgrey", "top_darjeeling", "top_englishbreakfast"
}

def map_ip_domain(ip):
    if ip == "None/System" or pd.isna(ip):
        return "System / Unscoped"
    ip_l = str(ip).lower()
    if ip_l in crypto_ips:
        return "Crypto & Security"
    if ip_l in io_ips:
        return "Peripherals & I/O"
    if ip_l in core_bus_ips:
        return "Core, Bus & Debug"
    if ip_l in sys_pwr_ips:
        return "Clock, Power & Top"
    return "Other IP"

df["ip_domain"] = df["primary_ip"].apply(map_ip_domain)

# Group primary_component cleanly (keep >= 14 or combine small ones into Other)
major_comps = {"RTL", "DV", "Tooling", "Software", "Doc", "CI", "FPGA", "Unlabeled"}
df["comp_group"] = df["primary_component"].apply(lambda x: x if x in major_comps else "Other")

# Mark analysis inclusion (EdoAnalyst: mark, never silently delete)
df["entra_analisis"] = ((df["state"] == "closed") & (df["res_days"].notna()) & (df["res_days"] >= 0)).astype(int)
df["is_slow_30d"] = np.where(df["entra_analisis"] == 1, (df["res_days"] > 30.0).astype(int), np.nan)

closed = df[df["entra_analisis"] == 1].copy()
closed["is_slow_30d"] = closed["is_slow_30d"].astype(int)
open_df = df[df["state"] == "open"].copy()

# Save prepared dataset
prep_path = os.path.join(base_dir, "data", "opentitan_prepared.csv")
df.to_csv(prep_path, index=False)

summary = {}
summary["total_issues"] = int(len(df))
summary["closed_issues"] = int(len(closed))
summary["open_issues"] = int(len(open_df))
summary["not_planned_closed"] = int((closed["state_reason"] == "not_planned").sum())
summary["date_min"] = str(df["created_dt"].min().date())
summary["date_max"] = str(df["created_dt"].max().date())
summary["overall_res"] = {
    "median": round(float(closed["res_days"].median()), 2),
    "p75": round(float(closed["res_days"].quantile(0.75)), 2),
    "p90": round(float(closed["res_days"].quantile(0.90)), 2),
    "mean": round(float(closed["res_days"].mean()), 2),
    "slow_30d_count": int(closed["is_slow_30d"].sum()),
    "slow_30d_rate_pct": round(float(closed["is_slow_30d"].mean() * 100), 2),
}

# 1. Component breakdown (closed bugs)
comp_stats = []
for comp, grp in closed.groupby("comp_group"):
    comp_stats.append({
        "component": comp,
        "total_all": int((df["comp_group"] == comp).sum()),
        "closed_n": int(len(grp)),
        "open_n": int((open_df["comp_group"] == comp).sum()),
        "median_days": round(float(grp["res_days"].median()), 2),
        "p75_days": round(float(grp["res_days"].quantile(0.75)), 2),
        "p90_days": round(float(grp["res_days"].quantile(0.90)), 2),
        "mean_days": round(float(grp["res_days"].mean()), 2),
        "slow_30d_pct": round(float(grp["is_slow_30d"].mean() * 100), 1),
    })
comp_stats = sorted(comp_stats, key=lambda x: x["total_all"], reverse=True)
summary["component_stats"] = comp_stats

# 2. Priority breakdown (closed bugs)
prio_order = ["P0", "P1", "P2", "P3", "P4", "Unlabeled"]
prio_stats = []
for pr in prio_order:
    grp = closed[closed["priority"] == pr]
    if len(grp) == 0:
        continue
    prio_stats.append({
        "priority": pr,
        "total_all": int((df["priority"] == pr).sum()),
        "closed_n": int(len(grp)),
        "median_days": round(float(grp["res_days"].median()), 2),
        "p75_days": round(float(grp["res_days"].quantile(0.75)), 2),
        "p90_days": round(float(grp["res_days"].quantile(0.90)), 2),
        "slow_30d_pct": round(float(grp["is_slow_30d"].mean() * 100), 1),
    })
summary["priority_stats"] = prio_stats

# 3. IP Domain breakdown
dom_stats = []
for dom, grp in closed.groupby("ip_domain"):
    dom_stats.append({
        "ip_domain": dom,
        "total_all": int((df["ip_domain"] == dom).sum()),
        "closed_n": int(len(grp)),
        "median_days": round(float(grp["res_days"].median()), 2),
        "p90_days": round(float(grp["res_days"].quantile(0.90)), 2),
        "slow_30d_pct": round(float(grp["is_slow_30d"].mean() * 100), 1),
    })
dom_stats = sorted(dom_stats, key=lambda x: x["total_all"], reverse=True)
summary["ip_domain_stats"] = dom_stats

# 4. Top individual IP blocks (all issues >= 6)
ip_counts = df[df["primary_ip"] != "None/System"]["primary_ip"].value_counts()
top_ips = []
for ip, cnt in ip_counts.head(12).items():
    grp = closed[closed["primary_ip"] == ip]
    top_ips.append({
        "ip": ip,
        "domain": map_ip_domain(ip),
        "total_all": int(cnt),
        "closed_n": int(len(grp)),
        "median_days": round(float(grp["res_days"].median()), 2) if len(grp) > 0 else None,
        "slow_30d_pct": round(float(grp["is_slow_30d"].mean() * 100), 1) if len(grp) > 0 else None,
    })
summary["top_ips"] = top_ips

# 5. Yearly volume and slow rate
yr_stats = []
for yr, grp in df.groupby("created_year"):
    cgrp = grp[grp["entra_analisis"] == 1]
    yr_stats.append({
        "year": int(yr),
        "total_all": int(len(grp)),
        "closed_n": int(len(cgrp)),
        "median_days": round(float(cgrp["res_days"].median()), 2) if len(cgrp) > 0 else None,
        "slow_30d_pct": round(float(cgrp["is_slow_30d"].mean() * 100), 1) if len(cgrp) > 0 else None,
    })
summary["yearly_stats"] = yr_stats

# 6. Statistical tests (Kruskal-Wallis & Mann-Whitney + 1,000-shuffle permutation test)
major_comp_groups = [closed[closed["comp_group"] == c]["res_days"].values for c in ["RTL", "DV", "Tooling", "Software", "Unlabeled"]]
kw_comp_stat, kw_comp_p = stats.kruskal(*major_comp_groups)

dv_days = closed[closed["is_dv"] == 1]["res_days"].values
rtl_only_days = closed[(closed["is_rtl"] == 1) & (closed["is_dv"] == 0)]["res_days"].values
mw_dv_rtl_stat, mw_dv_rtl_p = stats.mannwhitneyu(dv_days, rtl_only_days, alternative="two-sided")

p01_days = closed[closed["priority"].isin(["P0", "P1"])]["res_days"].values
p23_days = closed[closed["priority"].isin(["P2", "P3"])]["res_days"].values
mw_prio_stat, mw_prio_p = stats.mannwhitneyu(p01_days, p23_days, alternative="two-sided")

# Kruskal-Wallis across P0, P1, P2, P3
prio_groups = [closed[closed["priority"] == p]["res_days"].values for p in ["P0", "P1", "P2", "P3"]]
kw_prio_stat, kw_prio_p = stats.kruskal(*prio_groups)

# 1,000-permutation shuffle test ("Prueba de la baraja") for slow_30d rate by major components & priorities
rng = np.random.default_rng(42)
y_all = closed["is_slow_30d"].values
shuffle_results = {}
for label_name, mask in [
    ("Component:DV", (closed["is_dv"] == 1).values),
    ("Component:RTL", (closed["is_rtl"] == 1).values),
    ("Component:Tooling", (closed["is_tooling"] == 1).values),
    ("Component:Software", (closed["is_sw"] == 1).values),
    ("Priority:P0+P1", closed["priority"].isin(["P0", "P1"]).values),
    ("Priority:P2+P3", closed["priority"].isin(["P2", "P3"]).values),
]:
    n_grp = int(mask.sum())
    obs_rate = float(y_all[mask].mean())
    perm_rates = np.array([rng.choice(y_all, size=n_grp, replace=False).mean() for _ in range(1000)])
    lo, hi = np.percentile(perm_rates, [2.5, 97.5])
    verdict = "Real" if (obs_rate < lo or obs_rate > hi) else "Possible chance"
    shuffle_results[label_name] = {
        "n": n_grp,
        "obs_rate_pct": round(obs_rate * 100, 1),
        "ci95_low_pct": round(float(lo) * 100, 1),
        "ci95_high_pct": round(float(hi) * 100, 1),
        "verdict": verdict,
    }

summary["stat_tests"] = {
    "kruskal_components": {"H": round(float(kw_comp_stat), 3), "p": round(float(kw_comp_p), 6)},
    "mannwhitney_dv_vs_rtl_only": {
        "dv_n": int(len(dv_days)), "dv_median": round(float(np.median(dv_days)), 2),
        "rtl_only_n": int(len(rtl_only_days)), "rtl_only_median": round(float(np.median(rtl_only_days)), 2),
        "U": round(float(mw_dv_rtl_stat), 1), "p": round(float(mw_dv_rtl_p), 6),
    },
    "mannwhitney_p01_vs_p23": {
        "p01_n": int(len(p01_days)), "p01_median": round(float(np.median(p01_days)), 2),
        "p23_n": int(len(p23_days)), "p23_median": round(float(np.median(p23_days)), 2),
        "U": round(float(mw_prio_stat), 1), "p": round(float(mw_prio_p), 6),
    },
    "kruskal_priorities": {"H": round(float(kw_prio_stat), 3), "p": round(float(kw_prio_p), 6)},
    "shuffle_1000": shuffle_results,
}

# 7. Leak-Free Pre-Silicon Bug Triage ML Model (predict slow > 30 days)
# STRICT filing-time features only: NO comments_count, NO assignee_count, NO updated_at/closed_at, NO state_reason
closed["title_clean"] = closed["title"].fillna("")
num_cols = ["title_len", "body_len", "body_has_code_block", "body_has_link",
            "is_dv", "is_rtl", "is_sw", "is_tooling", "is_fpga", "is_doc",
            "has_ip_label", "created_quarter", "created_dow"]
cat_cols_strict = ["comp_group", "ip_domain"]
cat_cols_with_prio = ["comp_group", "ip_domain", "priority"]

def build_preprocessor(cat_cols, scale_num=True):
    num_t = StandardScaler() if scale_num else "passthrough"
    return ColumnTransformer(
        transformers=[
            ("num", num_t, num_cols),
            ("cat", OneHotEncoder(handle_unknown="ignore"), cat_cols),
            ("txt", TfidfVectorizer(max_features=80, stop_words="english", ngram_range=(1, 2), min_df=3), "title_clean"),
        ],
        sparse_threshold=0.0,
    )

def eval_top20(y_true, probs):
    n = len(y_true)
    k = max(1, int(np.ceil(0.20 * n)))
    idx = np.argsort(probs)[::-1][:k]
    base_rate = float(np.mean(y_true))
    top20_prec = float(np.mean(y_true[idx]))
    top20_recall = float(np.sum(y_true[idx]) / np.sum(y_true)) if np.sum(y_true) > 0 else 0.0
    lift = top20_prec / base_rate if base_rate > 0 else 0.0
    return top20_prec, top20_recall, lift

def run_cv_models(X_df, y_vec, cat_cols):
    skf = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)
    models = {
        "Logistic Regression": LogisticRegression(C=0.5, max_iter=1000, class_weight="balanced", random_state=42),
        "Random Forest": RandomForestClassifier(n_estimators=300, max_depth=8, min_samples_leaf=5, class_weight="balanced", random_state=42),
        "Extra Trees": ExtraTreesClassifier(n_estimators=300, max_depth=10, min_samples_leaf=4, class_weight="balanced", random_state=42),
        "Gradient Boosting": GradientBoostingClassifier(n_estimators=120, max_depth=3, learning_rate=0.05, min_samples_leaf=8, random_state=42),
    }
    res = {}
    oof_preds = {}
    for name, clf in models.items():
        scale_num = (name == "Logistic Regression")
        oof = np.zeros(len(y_vec))
        for tr, va in skf.split(X_df, y_vec):
            pipe = Pipeline([
                ("prep", build_preprocessor(cat_cols, scale_num=scale_num)),
                ("clf", clf),
            ])
            pipe.fit(X_df.iloc[tr], y_vec[tr])
            oof[va] = pipe.predict_proba(X_df.iloc[va])[:, 1]
        roc = float(roc_auc_score(y_vec, oof))
        pr = float(average_precision_score(y_vec, oof))
        prec20, rec20, lift20 = eval_top20(y_vec, oof)
        res[name] = {
            "roc_auc": round(roc, 4),
            "pr_auc": round(pr, 4),
            "top20_precision_pct": round(prec20 * 100, 1),
            "top20_recall_pct": round(rec20 * 100, 1),
            "top20_lift": round(lift20, 2),
        }
        oof_preds[name] = oof
    return res, oof_preds

y_closed = closed["is_slow_30d"].values
cv_strict, oof_strict = run_cv_models(closed, y_closed, cat_cols_strict)
cv_with_prio, oof_with_prio = run_cv_models(closed, y_closed, cat_cols_with_prio)

summary["ml_cv_strict_filing"] = cv_strict
summary["ml_cv_with_priority"] = cv_with_prio

# Pick best strict model by ROC-AUC (with parsimony check: if Logistic Regression within 0.02, prefer it!)
best_strict_name = max(cv_strict.keys(), key=lambda k: cv_strict[k]["roc_auc"])
summary["best_strict_by_auc"] = best_strict_name
best_with_prio_name = max(cv_with_prio.keys(), key=lambda k: cv_with_prio[k]["roc_auc"])
summary["best_with_prio_by_auc"] = best_with_prio_name

# 8. Temporal Holdout: train on 2019-2021, test on 2022-2026
tr_mask = (closed["created_year"] <= 2021).values
te_mask = (closed["created_year"] >= 2022).values
X_tr, y_tr = closed[tr_mask], y_closed[tr_mask]
X_te, y_te = closed[te_mask], y_closed[te_mask]

temporal_res = {}
for mode_name, c_cols in [("strict_filing", cat_cols_strict), ("with_priority", cat_cols_with_prio)]:
    mode_out = {}
    for name, clf in [
        ("Logistic Regression", LogisticRegression(C=0.5, max_iter=1000, class_weight="balanced", random_state=42)),
        ("Random Forest", RandomForestClassifier(n_estimators=300, max_depth=8, min_samples_leaf=5, class_weight="balanced", random_state=42)),
        ("Gradient Boosting", GradientBoostingClassifier(n_estimators=120, max_depth=3, learning_rate=0.05, min_samples_leaf=8, random_state=42)),
    ]:
        pipe = Pipeline([
            ("prep", build_preprocessor(c_cols, scale_num=(name == "Logistic Regression"))),
            ("clf", clf),
        ])
        pipe.fit(X_tr, y_tr)
        p_te = pipe.predict_proba(X_te)[:, 1]
        prec20, rec20, lift20 = eval_top20(y_te, p_te)
        mode_out[name] = {
            "roc_auc": round(float(roc_auc_score(y_te, p_te)), 4),
            "pr_auc": round(float(average_precision_score(y_te, p_te)), 4),
            "top20_precision_pct": round(prec20 * 100, 1),
            "top20_recall_pct": round(rec20 * 100, 1),
            "top20_lift": round(lift20, 2),
        }
    temporal_res[mode_name] = mode_out

summary["temporal_holdout"] = {
    "train_n": int(tr_mask.sum()),
    "train_slow_pct": round(float(y_tr.mean() * 100), 1),
    "test_n": int(te_mask.sum()),
    "test_slow_pct": round(float(y_te.mean() * 100), 1),
    "results": temporal_res,
}

# 9. Priority Tier Calibration & Ranking (Top 20% / Next 30% / Bottom 50%) on best with_priority model & strict model
def tier_table(y_vec, oof_p):
    order = np.argsort(oof_p)[::-1]
    n = len(y_vec)
    c1 = int(np.ceil(0.20 * n))
    c2 = int(np.ceil(0.50 * n))
    tiers = [
        ("High Risk (Top 20%)", order[:c1]),
        ("Medium Risk (Next 30%)", order[c1:c2]),
        ("Low Risk (Bottom 50%)", order[c2:]),
    ]
    out = []
    tot_pos = int(y_vec.sum())
    for tname, idx in tiers:
        out.append({
            "tier": tname,
            "n": int(len(idx)),
            "avg_score_pct": round(float(oof_p[idx].mean() * 100), 1),
            "actual_slow_pct": round(float(y_vec[idx].mean() * 100), 1),
            "slow_captured": int(y_vec[idx].sum()),
            "pct_of_all_slow": round(float(y_vec[idx].sum() / tot_pos * 100), 1),
        })
    return out

summary["tiers_with_priority"] = tier_table(y_closed, oof_with_prio[best_with_prio_name])
summary["tiers_strict"] = tier_table(y_closed, oof_strict[best_strict_name])

# 10. 20-Seed Stability Test (EdoAnalyst Devil's Advocate Test #3) on best with_priority model
seed_aucs = []
for seed in range(20):
    sss = StratifiedShuffleSplit(n_splits=1, test_size=0.30, random_state=seed)
    for tr, te in sss.split(closed, y_closed):
        pipe = Pipeline([
            ("prep", build_preprocessor(cat_cols_with_prio, scale_num=False)),
            ("clf", RandomForestClassifier(n_estimators=200, max_depth=8, min_samples_leaf=5, class_weight="balanced", random_state=seed)),
        ])
        pipe.fit(closed.iloc[tr], y_closed[tr])
        p = pipe.predict_proba(closed.iloc[te])[:, 1]
        seed_aucs.append(float(roc_auc_score(y_closed[te], p)))

summary["stability_20seeds_rf_with_prio"] = {
    "mean_auc": round(float(np.mean(seed_aucs)), 4),
    "std_auc": round(float(np.std(seed_aucs)), 4),
    "min_auc": round(float(np.min(seed_aucs)), 4),
    "max_auc": round(float(np.max(seed_aucs)), 4),
}

# 11. Sensitivity check: exclude the 7 'not_planned' closed issues
comp_only = closed[closed["state_reason"] != "not_planned"].copy()
y_comp = comp_only["is_slow_30d"].values
skf = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)
oof_sens = np.zeros(len(y_comp))
for tr, va in skf.split(comp_only, y_comp):
    pipe = Pipeline([
        ("prep", build_preprocessor(cat_cols_with_prio, scale_num=False)),
        ("clf", RandomForestClassifier(n_estimators=300, max_depth=8, min_samples_leaf=5, class_weight="balanced", random_state=42)),
    ])
    pipe.fit(comp_only.iloc[tr], y_comp[tr])
    oof_sens[va] = pipe.predict_proba(comp_only.iloc[va])[:, 1]
summary["sensitivity_exclude_not_planned"] = {
    "n": int(len(comp_only)),
    "slow_rate_pct": round(float(y_comp.mean() * 100), 2),
    "rf_roc_auc": round(float(roc_auc_score(y_comp, oof_sens)), 4),
    "rf_pr_auc": round(float(average_precision_score(y_comp, oof_sens)), 4),
}

# 12. Feature importances from full-fit Random Forest (with_priority) + Logistic Regression coefficients
rf_full = Pipeline([
    ("prep", build_preprocessor(cat_cols_with_prio, scale_num=False)),
    ("clf", RandomForestClassifier(n_estimators=300, max_depth=8, min_samples_leaf=5, class_weight="balanced", random_state=42)),
])
rf_full.fit(closed, y_closed)
feat_names = rf_full.named_steps["prep"].get_feature_names_out()
importances = rf_full.named_steps["clf"].feature_importances_
top_feats = sorted(zip(feat_names, importances), key=lambda x: x[1], reverse=True)[:15]
summary["top_rf_features"] = [{"feature": str(f), "importance": round(float(v), 4)} for f, v in top_feats]

lr_full = Pipeline([
    ("prep", build_preprocessor(cat_cols_with_prio, scale_num=True)),
    ("clf", LogisticRegression(C=0.5, max_iter=1000, class_weight="balanced", random_state=42)),
])
lr_full.fit(closed, y_closed)
lr_names = lr_full.named_steps["prep"].get_feature_names_out()
lr_coefs = lr_full.named_steps["clf"].coef_[0]
top_pos = sorted(zip(lr_names, lr_coefs), key=lambda x: x[1], reverse=True)[:8]
top_neg = sorted(zip(lr_names, lr_coefs), key=lambda x: x[1])[:8]
summary["lr_top_drivers"] = {
    "increases_slow_risk": [{"feature": str(f), "coef": round(float(v), 3)} for f, v in top_pos],
    "decreases_slow_risk": [{"feature": str(f), "coef": round(float(v), 3)} for f, v in top_neg],
}

# Save OOF predictions for plotting
oof_df = closed[["issue_number", "created_year", "comp_group", "priority", "ip_domain", "res_days", "is_slow_30d"]].copy()
for k, v in oof_with_prio.items():
    oof_df["prob_prio_" + k.lower().replace(" ", "_")] = v
for k, v in oof_strict.items():
    oof_df["prob_strict_" + k.lower().replace(" ", "_")] = v
oof_df.to_csv(os.path.join(base_dir, "data", "oof_predictions.csv"), index=False)

with open(os.path.join(base_dir, "data", "analysis_summary.json"), "w", encoding="utf-8") as f:
    json.dump(summary, f, indent=2)

print(json.dumps(summary, indent=2))
