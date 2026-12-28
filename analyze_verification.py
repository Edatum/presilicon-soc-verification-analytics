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

CENSOR_DATE = pd.Timestamp("2026-12-27", tz="UTC")
IP_LABEL_START = "2021-03-01"

# Parse timestamps and compute resolution time in days
df["created_dt"] = pd.to_datetime(df["created_at"], utc=True)
df["closed_dt"] = pd.to_datetime(df["closed_at"], utc=True, errors="coerce")
df["res_days"] = (df["closed_dt"] - df["created_dt"]).dt.total_seconds() / 86400.0
df["created_year"] = df["created_dt"].dt.year
df["created_quarter"] = df["created_dt"].dt.quarter
df["created_dow"] = df["created_dt"].dt.dayofweek
df["has_ip_label"] = (df["primary_ip"] != "None/System").astype(int)

# Map IP blocks to SoC architecture domains.
# flash_ctrl is mapped to Crypto & Security because OpenTitan flash_ctrl
# implements scrambling, integrity, and key-manager paths, not only storage I/O.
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

# Group primary_component: keep groups with n >= 14, combine smaller ones into Other
major_comps = {"RTL", "DV", "Tooling", "Software", "Doc", "CI", "FPGA", "Unlabeled"}
df["comp_group"] = df["primary_component"].apply(lambda x: x if x in major_comps else "Other")

# Dual-priority handling: first Priority:* label in the snapshot label list is kept.
df["priority_label_count"] = df["all_labels"].fillna("").apply(
    lambda s: sum(1 for tok in str(s).split("|") if tok.startswith("Priority:"))
)

# Mark analysis inclusion (mark, never silently delete)
df["entra_analisis"] = ((df["state"] == "closed") & (df["res_days"].notna()) & (df["res_days"] >= 0)).astype(int)
df["is_slow_30d"] = np.where(df["entra_analisis"] == 1, (df["res_days"] > 30.0).astype(int), np.nan)

closed = df[df["entra_analisis"] == 1].copy()
closed["is_slow_30d"] = closed["is_slow_30d"].astype(int)
open_df = df[df["state"] == "open"].copy()

# Survival table: closed bugs are events; open bugs are right-censored at 2026-12-27
df["km_event"] = (df["state"] == "closed").astype(int)
df["km_duration"] = np.where(
    df["km_event"] == 1,
    df["res_days"],
    (CENSOR_DATE - df["created_dt"]).dt.total_seconds() / 86400.0,
)

# Save prepared dataset
prep_path = os.path.join(base_dir, "data", "opentitan_prepared.csv")
df.to_csv(prep_path, index=False)


def pack_p(p):
    p = float(p)
    if (not np.isfinite(p)) or p < 0.001:
        display = "< 0.001"
        stored = p if np.isfinite(p) and p > 0 else 0.0
    else:
        display = f"{p:.4f}"
        stored = round(p, 6)
    return stored, display


def kaplan_meier(duration, event):
    duration = np.asarray(duration, dtype=float)
    event = np.asarray(event, dtype=int)
    order = np.argsort(duration, kind="mergesort")
    duration, event = duration[order], event[order]
    n = int(len(duration))
    times = []
    surv = []
    at_risk = n
    s = 1.0
    i = 0
    while i < n:
        t = duration[i]
        d = 0
        c = 0
        while i < n and duration[i] == t:
            if event[i] == 1:
                d += 1
            else:
                c += 1
            i += 1
        if d > 0 and at_risk > 0:
            s *= (1.0 - d / at_risk)
            times.append(float(t))
            surv.append(float(s))
        at_risk -= (d + c)
    times = np.asarray(times, dtype=float)
    surv = np.asarray(surv, dtype=float)

    def quantile_time(fail_p):
        if len(times) == 0:
            return None
        target = 1.0 - fail_p
        idx = np.where(surv <= target + 1e-15)[0]
        if len(idx) == 0:
            return None
        return round(float(times[idx[0]]), 2)

    def survival_at(t):
        if len(times) == 0:
            return 1.0
        idx = np.where(times <= t)[0]
        if len(idx) == 0:
            return 1.0
        return float(surv[idx[-1]])

    s30 = survival_at(30.0)
    return {
        "n": n,
        "events": int(event.sum()),
        "censored": int((event == 0).sum()),
        "km_median_days": quantile_time(0.5),
        "km_p90_days": quantile_time(0.9),
        "km_survival_30d": round(s30, 4),
        "km_survival_30d_pct": round(s30 * 100, 1),
        "km_closed_by_30d_pct": round((1.0 - s30) * 100, 1),
    }


def km_group_table(frame, col, order=None):
    rows = []
    values = order if order is not None else sorted(frame[col].dropna().unique())
    for key in values:
        grp = frame[frame[col] == key]
        if len(grp) == 0:
            continue
        closed_grp = grp[grp["entra_analisis"] == 1]
        rec = kaplan_meier(grp["km_duration"], grp["km_event"])
        rec[col] = key if not isinstance(key, (np.integer,)) else int(key)
        rec["closed_n"] = int(len(closed_grp))
        rec["closed_median_days"] = round(float(closed_grp["res_days"].median()), 2) if len(closed_grp) else None
        rec["closed_p90_days"] = round(float(closed_grp["res_days"].quantile(0.90)), 2) if len(closed_grp) else None
        rec["closed_slow_30d_pct"] = round(float(closed_grp["is_slow_30d"].mean() * 100), 1) if len(closed_grp) else None
        rows.append(rec)
    return rows


summary = {}
summary["total_issues"] = int(len(df))
summary["closed_issues"] = int(len(closed))
summary["open_issues"] = int(len(open_df))
summary["not_planned_closed"] = int((closed["state_reason"] == "not_planned").sum())
summary["date_min"] = str(df["created_dt"].min().date())
summary["date_max"] = str(df["created_dt"].max().date())
summary["censor_date"] = "2026-12-27"
summary["label_snapshot_date"] = "2026-12-27"
summary["label_timing_note"] = (
    "priority, comp_group, ip_domain, is_dv, and is_rtl come from the current GitHub "
    "snapshot labels collected on 2026-12-27. They are not guaranteed filing-time labels. "
    "Many priority labels are applied more than 24 hours after issue creation or revised later."
)
summary["overall_res"] = {
    "median": round(float(closed["res_days"].median()), 2),
    "p75": round(float(closed["res_days"].quantile(0.75)), 2),
    "p90": round(float(closed["res_days"].quantile(0.90)), 2),
    "mean": round(float(closed["res_days"].mean()), 2),
    "slow_30d_count": int(closed["is_slow_30d"].sum()),
    "slow_30d_rate_pct": round(float(closed["is_slow_30d"].mean() * 100), 2),
}

open_age_days = (CENSOR_DATE - open_df["created_dt"]).dt.total_seconds() / 86400.0
summary["open_backlog"] = {
    "n": int(len(open_df)),
    "older_than_30d": int((open_age_days > 30).sum()),
    "older_than_365d": int((open_age_days > 365).sum()),
    "min_age_days": round(float(open_age_days.min()), 2) if len(open_df) else None,
    "max_age_days": round(float(open_age_days.max()), 2) if len(open_df) else None,
}

# Kaplan-Meier right-censored survival, overall and by group
km_overall = kaplan_meier(df["km_duration"], df["km_event"])
km_overall["closed_median_days"] = summary["overall_res"]["median"]
km_overall["closed_p90_days"] = summary["overall_res"]["p90"]
km_overall["closed_slow_30d_pct"] = summary["overall_res"]["slow_30d_rate_pct"]
summary["kaplan_meier"] = {
    "censor_date": "2026-12-27",
    "method": "Kaplan-Meier; closed bugs are events, open bugs are right-censored at the collection date",
    "overall": km_overall,
    "by_component": km_group_table(
        df, "comp_group",
        order=["RTL", "Unlabeled", "DV", "Tooling", "Software", "Doc", "CI", "Other", "FPGA"],
    ),
    "by_priority": km_group_table(df, "priority", order=["P0", "P1", "P2", "P3", "P4", "Unlabeled"]),
    "by_year": km_group_table(df, "created_year", order=list(range(2019, 2027))),
}

# Threshold sensitivity for the slow-closure definition
threshold_rows = []
for thr in (14, 30, 60, 90):
    rate = float((closed["res_days"] > thr).mean() * 100)
    threshold_rows.append({
        "threshold_days": thr,
        "slow_count": int((closed["res_days"] > thr).sum()),
        "slow_rate_pct": round(rate, 2),
    })
summary["threshold_sensitivity"] = threshold_rows

# 1. Component breakdown (closed bugs, primary-component grouping)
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

# Multi-label component flags used by the shuffle test and Chart 1
multilabel_stats = []
for name, flag in [("DV", "is_dv"), ("RTL", "is_rtl"), ("Tooling", "is_tooling"), ("Software", "is_sw")]:
    grp = closed[closed[flag] == 1]
    multilabel_stats.append({
        "component": name,
        "definition": "multi-label flag",
        "closed_n": int(len(grp)),
        "median_days": round(float(grp["res_days"].median()), 2),
        "slow_30d_pct": round(float(grp["is_slow_30d"].mean() * 100), 1),
    })
summary["component_multilabel_stats"] = multilabel_stats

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

# P3 vs P0 gap by filing period
period_gap = []
for period_name, mask in [
    ("created_on_or_before_2021", closed["created_year"] <= 2021),
    ("created_on_or_after_2022", closed["created_year"] >= 2022),
]:
    sub = closed[mask]
    p0 = sub[sub["priority"] == "P0"]["res_days"]
    p3 = sub[sub["priority"] == "P3"]["res_days"]
    period_gap.append({
        "period": period_name,
        "p0_n": int(len(p0)),
        "p0_median_days": round(float(p0.median()), 2) if len(p0) else None,
        "p3_n": int(len(p3)),
        "p3_median_days": round(float(p3.median()), 2) if len(p3) else None,
        "p3_minus_p0_median_days": round(float(p3.median() - p0.median()), 2) if len(p0) and len(p3) else None,
    })
summary["p3_vs_p0_by_period"] = period_gap

dual_priority = df[df["priority_label_count"] > 1][
    ["issue_number", "all_labels", "priority", "state"]
].to_dict(orient="records")
summary["dual_priority_issues"] = [
    {
        "issue_number": int(r["issue_number"]),
        "all_labels": r["all_labels"],
        "assigned_priority": r["priority"],
        "rule": "first Priority:* label in the snapshot label list",
    }
    for r in dual_priority
]

# 3. IP Domain breakdown
dom_stats = []
for dom, grp in closed.groupby("ip_domain"):
    first_created = df.loc[df["ip_domain"] == dom, "created_dt"].min()
    ip_tagged = df[(df["ip_domain"] == dom) & (df["primary_ip"] != "None/System")]
    first_ip = ip_tagged["created_dt"].min() if len(ip_tagged) else pd.NaT
    dom_stats.append({
        "ip_domain": dom,
        "total_all": int((df["ip_domain"] == dom).sum()),
        "closed_n": int(len(grp)),
        "median_days": round(float(grp["res_days"].median()), 2),
        "p90_days": round(float(grp["res_days"].quantile(0.90)), 2),
        "slow_30d_pct": round(float(grp["is_slow_30d"].mean() * 100), 1),
        "first_created": str(first_created.date()) if pd.notna(first_created) else None,
        "first_ip_tagged_created": str(first_ip.date()) if pd.notna(first_ip) else None,
        "active_label_period": (
            f"{IP_LABEL_START} to {summary['date_max']}" if dom != "System / Unscoped" else f"{summary['date_min']} to {summary['date_max']}"
        ),
    })
dom_stats = sorted(dom_stats, key=lambda x: x["total_all"], reverse=True)
summary["ip_domain_stats"] = dom_stats
summary["ip_label_period"] = {
    "first_ip_tagged_created": IP_LABEL_START,
    "ip_tagged_n": int((df["primary_ip"] != "None/System").sum()),
    "note": "IP: labels appear on issues created from 2021-03-01 in this snapshot. Earlier bugs are mostly System / Unscoped.",
}

# 4. Top individual IP blocks (all issues >= 6)
ip_counts = df[df["primary_ip"] != "None/System"]["primary_ip"].value_counts()
top_ips = []
for ip, cnt in ip_counts.head(12).items():
    grp = closed[closed["primary_ip"] == ip]
    ip_all = df[df["primary_ip"] == ip]
    top_ips.append({
        "ip": ip,
        "domain": map_ip_domain(ip),
        "total_all": int(cnt),
        "closed_n": int(len(grp)),
        "n": int(cnt),
        "median_days": round(float(grp["res_days"].median()), 2) if len(grp) > 0 else None,
        "slow_30d_pct": round(float(grp["is_slow_30d"].mean() * 100), 1) if len(grp) > 0 else None,
        "first_created": str(ip_all["created_dt"].min().date()),
        "active_label_period": f"{ip_all['created_dt'].min().date()} to {ip_all['created_dt'].max().date()}",
        "domain_mapping_note": (
            "Mapped to Crypto & Security because OpenTitan flash_ctrl implements scrambling, integrity, and key-manager paths."
            if ip == "flash_ctrl" else None
        ),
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
        "open_n": int((grp["state"] == "open").sum()),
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

prio_groups = [closed[closed["priority"] == p]["res_days"].values for p in ["P0", "P1", "P2", "P3"]]
kw_prio_stat, kw_prio_p = stats.kruskal(*prio_groups)

# 1,000-permutation shuffle test for slow_30d rate by multi-label component flags and priorities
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
        "definition": "multi-label flag" if label_name.startswith("Component:") else "snapshot priority label",
        "obs_rate_pct": round(obs_rate * 100, 1),
        "ci95_low_pct": round(float(lo) * 100, 1),
        "ci95_high_pct": round(float(hi) * 100, 1),
        "verdict": verdict,
    }

kw_comp_p_stored, kw_comp_p_disp = pack_p(kw_comp_p)
mw_dv_p_stored, mw_dv_p_disp = pack_p(mw_dv_rtl_p)
mw_prio_p_stored, mw_prio_p_disp = pack_p(mw_prio_p)
kw_prio_p_stored, kw_prio_p_disp = pack_p(kw_prio_p)

summary["stat_tests"] = {
    "kruskal_components": {"H": round(float(kw_comp_stat), 3), "p": kw_comp_p_stored, "p_display": kw_comp_p_disp},
    "mannwhitney_dv_vs_rtl_only": {
        "dv_n": int(len(dv_days)), "dv_median": round(float(np.median(dv_days)), 2),
        "rtl_only_n": int(len(rtl_only_days)), "rtl_only_median": round(float(np.median(rtl_only_days)), 2),
        "U": round(float(mw_dv_rtl_stat), 1), "p": mw_dv_p_stored, "p_display": mw_dv_p_disp,
    },
    "mannwhitney_p01_vs_p23": {
        "p01_n": int(len(p01_days)), "p01_median": round(float(np.median(p01_days)), 2),
        "p23_n": int(len(p23_days)), "p23_median": round(float(np.median(p23_days)), 2),
        "U": round(float(mw_prio_stat), 1), "p": mw_prio_p_stored, "p_display": mw_prio_p_disp,
    },
    "kruskal_priorities": {"H": round(float(kw_prio_stat), 3), "p": kw_prio_p_stored, "p_display": kw_prio_p_disp},
    "shuffle_1000": shuffle_results,
}

# 7. Preprocessing-leak-free triage models.
# Exclude post-close fields: comments_count, assignee_count, updated_at, closed_at, state_reason.
# Snapshot labels (priority, component, IP, is_dv, is_rtl) carry triage-time leakage risk.
closed["title_clean"] = closed["title"].fillna("")
num_cols = ["title_len", "body_len", "body_has_code_block", "body_has_link",
            "is_dv", "is_rtl", "is_sw", "is_tooling", "is_fpga", "is_doc",
            "has_ip_label", "created_quarter", "created_dow"]
cat_cols_without_prio = ["comp_group", "ip_domain"]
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

def bootstrap_ci(y_true, probs, n_boot=1000, seed=42):
    rng_b = np.random.default_rng(seed)
    y_true = np.asarray(y_true)
    probs = np.asarray(probs)
    n = len(y_true)
    aucs = []
    lifts = []
    for _ in range(n_boot):
        idx = rng_b.integers(0, n, n)
        y_b = y_true[idx]
        p_b = probs[idx]
        if len(np.unique(y_b)) < 2:
            continue
        aucs.append(float(roc_auc_score(y_b, p_b)))
        _, _, lift_b = eval_top20(y_b, p_b)
        lifts.append(float(lift_b))
    auc_lo, auc_hi = np.percentile(aucs, [2.5, 97.5])
    lift_lo, lift_hi = np.percentile(lifts, [2.5, 97.5])
    return {
        "roc_auc_ci95_low": round(float(auc_lo), 4),
        "roc_auc_ci95_high": round(float(auc_hi), 4),
        "top20_lift_ci95_low": round(float(lift_lo), 2),
        "top20_lift_ci95_high": round(float(lift_hi), 2),
        "n_boot": int(len(aucs)),
    }

def model_bank():
    return {
        "Logistic Regression": LogisticRegression(C=0.5, max_iter=1000, class_weight="balanced", random_state=42),
        "Random Forest": RandomForestClassifier(n_estimators=300, max_depth=8, min_samples_leaf=5, class_weight="balanced", random_state=42),
        "Extra Trees": ExtraTreesClassifier(n_estimators=300, max_depth=10, min_samples_leaf=4, class_weight="balanced", random_state=42),
        "Gradient Boosting": GradientBoostingClassifier(n_estimators=120, max_depth=3, learning_rate=0.05, min_samples_leaf=8, random_state=42),
    }

def run_cv_models(X_df, y_vec, cat_cols):
    skf = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)
    models = model_bank()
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
cv_without_prio, oof_without_prio = run_cv_models(closed, y_closed, cat_cols_without_prio)
cv_with_prio, oof_with_prio = run_cv_models(closed, y_closed, cat_cols_with_prio)

summary["ml_cv_without_priority"] = cv_without_prio
summary["ml_cv_with_priority"] = cv_with_prio
# Backward-compatible alias used by older chart scripts if needed
summary["ml_cv_strict_filing"] = cv_without_prio

best_without_prio_name = max(cv_without_prio.keys(), key=lambda k: cv_without_prio[k]["roc_auc"])
summary["best_without_priority_by_auc"] = best_without_prio_name
summary["best_strict_by_auc"] = best_without_prio_name
best_with_prio_name = max(cv_with_prio.keys(), key=lambda k: cv_with_prio[k]["roc_auc"])
summary["best_with_prio_by_auc"] = best_with_prio_name

summary["ml_cv_side_by_side"] = []
for name in ["Extra Trees", "Random Forest", "Logistic Regression", "Gradient Boosting"]:
    summary["ml_cv_side_by_side"].append({
        "model": name,
        "with_priority_roc_auc": cv_with_prio[name]["roc_auc"],
        "without_priority_roc_auc": cv_without_prio[name]["roc_auc"],
        "with_priority_top20_lift": cv_with_prio[name]["top20_lift"],
        "without_priority_top20_lift": cv_without_prio[name]["top20_lift"],
    })

# 8. Temporal Holdout: train on 2019-2021, test on 2022-2026
tr_mask = (closed["created_year"] <= 2021).values
te_mask = (closed["created_year"] >= 2022).values
X_tr, y_tr = closed[tr_mask], y_closed[tr_mask]
X_te, y_te = closed[te_mask], y_closed[te_mask]

temporal_res = {}
temporal_preds = {}
for mode_name, c_cols in [("without_priority", cat_cols_without_prio), ("with_priority", cat_cols_with_prio)]:
    mode_out = {}
    mode_pred = {}
    for name, clf in model_bank().items():
        pipe = Pipeline([
            ("prep", build_preprocessor(c_cols, scale_num=(name == "Logistic Regression"))),
            ("clf", clf),
        ])
        pipe.fit(X_tr, y_tr)
        p_te = pipe.predict_proba(X_te)[:, 1]
        prec20, rec20, lift20 = eval_top20(y_te, p_te)
        rec = {
            "roc_auc": round(float(roc_auc_score(y_te, p_te)), 4),
            "pr_auc": round(float(average_precision_score(y_te, p_te)), 4),
            "top20_precision_pct": round(prec20 * 100, 1),
            "top20_recall_pct": round(rec20 * 100, 1),
            "top20_lift": round(lift20, 2),
        }
        rec.update(bootstrap_ci(y_te, p_te, n_boot=1000, seed=42))
        mode_out[name] = rec
        mode_pred[name] = p_te
    temporal_res[mode_name] = mode_out
    temporal_preds[mode_name] = mode_pred

summary["temporal_holdout"] = {
    "train_n": int(tr_mask.sum()),
    "train_slow_pct": round(float(y_tr.mean() * 100), 1),
    "test_n": int(te_mask.sum()),
    "test_slow_pct": round(float(y_te.mean() * 100), 1),
    "train_years": "2019-2021",
    "test_years": "2022-2026",
    "results": temporal_res,
}

summary["temporal_holdout_side_by_side"] = []
for name in ["Extra Trees", "Random Forest", "Logistic Regression", "Gradient Boosting"]:
    wp = temporal_res["with_priority"][name]
    np_ = temporal_res["without_priority"][name]
    summary["temporal_holdout_side_by_side"].append({
        "model": name,
        "with_priority_roc_auc": wp["roc_auc"],
        "with_priority_roc_auc_ci95": [wp["roc_auc_ci95_low"], wp["roc_auc_ci95_high"]],
        "without_priority_roc_auc": np_["roc_auc"],
        "without_priority_roc_auc_ci95": [np_["roc_auc_ci95_low"], np_["roc_auc_ci95_high"]],
        "with_priority_top20_lift": wp["top20_lift"],
        "without_priority_top20_lift": np_["top20_lift"],
        "with_priority_top20_lift_ci95": [wp["top20_lift_ci95_low"], wp["top20_lift_ci95_high"]],
        "without_priority_top20_lift_ci95": [np_["top20_lift_ci95_low"], np_["top20_lift_ci95_high"]],
    })

# Same-model CV vs temporal holdout comparison
summary["cv_vs_temporal_same_model"] = []
for name in ["Extra Trees", "Random Forest"]:
    for mode, cv_block in [("with_priority", cv_with_prio), ("without_priority", cv_without_prio)]:
        hold = temporal_res[mode][name]
        summary["cv_vs_temporal_same_model"].append({
            "model": name,
            "feature_set": mode,
            "cv_roc_auc": cv_block[name]["roc_auc"],
            "temporal_roc_auc": hold["roc_auc"],
            "temporal_roc_auc_ci95": [hold["roc_auc_ci95_low"], hold["roc_auc_ci95_high"]],
            "cv_top20_lift": cv_block[name]["top20_lift"],
            "temporal_top20_lift": hold["top20_lift"],
            "temporal_top20_lift_ci95": [hold["top20_lift_ci95_low"], hold["top20_lift_ci95_high"]],
        })

# 9. Priority Tier Calibration & Ranking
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
            "slow_captured": int(y_vec[idx].sum()),
            "actual_slow_pct": round(float(y_vec[idx].mean() * 100), 1),
            "pct_of_all_slow": round(float(y_vec[idx].sum() / tot_pos * 100), 1),
        })
    return out

summary["tiers_with_priority"] = tier_table(y_closed, oof_with_prio[best_with_prio_name])
summary["tiers_without_priority"] = tier_table(y_closed, oof_without_prio[best_without_prio_name])
summary["tiers_strict"] = summary["tiers_without_priority"]

# 10. 20-Seed Stability Test on Random Forest with priority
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
summary["lr_top_associations"] = {
    "higher_slow_score": [{"feature": str(f), "coef": round(float(v), 3)} for f, v in top_pos],
    "lower_slow_score": [{"feature": str(f), "coef": round(float(v), 3)} for f, v in top_neg],
}
summary["lr_top_drivers"] = {
    "increases_slow_risk": summary["lr_top_associations"]["higher_slow_score"],
    "decreases_slow_risk": summary["lr_top_associations"]["lower_slow_score"],
}

summary["decision_log"] = {
    "slow_threshold_days": 30,
    "slow_threshold_note": "Slow closure is defined as more than 30 days. Threshold sensitivity is stored in threshold_sensitivity.",
    "component_grouping": "Primary components with fewer than 14 issues are grouped as Other. FPGA has n=14 and is kept.",
    "ip_domain_mapping": "flash_ctrl is mapped to Crypto & Security because OpenTitan flash_ctrl implements scrambling, integrity, and key-manager paths.",
    "dual_priority_rule": "Issue 15052 carries Priority:P0 and Priority:P2. The first Priority:* label in the snapshot list is kept (P0).",
    "label_snapshot": "priority, component, IP domain, is_dv, and is_rtl are current snapshot labels from 2026-12-27, not guaranteed filing-time labels.",
}

# Save OOF predictions for plotting
oof_df = closed[["issue_number", "created_year", "comp_group", "priority", "ip_domain", "res_days", "is_slow_30d"]].copy()
for k, v in oof_with_prio.items():
    oof_df["prob_prio_" + k.lower().replace(" ", "_")] = v
for k, v in oof_without_prio.items():
    oof_df["prob_noprio_" + k.lower().replace(" ", "_")] = v
    oof_df["prob_strict_" + k.lower().replace(" ", "_")] = v
oof_df.to_csv(os.path.join(base_dir, "data", "oof_predictions.csv"), index=False)

with open(os.path.join(base_dir, "data", "analysis_summary.json"), "w", encoding="utf-8") as f:
    json.dump(summary, f, indent=2)

print(json.dumps({
    "overall_res": summary["overall_res"],
    "kaplan_meier_overall": summary["kaplan_meier"]["overall"],
    "open_backlog": summary["open_backlog"],
    "ml_cv_side_by_side": summary["ml_cv_side_by_side"],
    "temporal_holdout_side_by_side": summary["temporal_holdout_side_by_side"],
    "p_displays": {
        "mannwhitney_p01_vs_p23": summary["stat_tests"]["mannwhitney_p01_vs_p23"]["p_display"],
        "kruskal_priorities": summary["stat_tests"]["kruskal_priorities"]["p_display"],
    },
}, indent=2))
print("ANALYSIS_OK")
