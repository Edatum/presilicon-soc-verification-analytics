import json
import os
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Patch

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
base_dir = BASE_DIR
chart_dir = os.path.join(base_dir, "charts")
os.makedirs(chart_dir, exist_ok=True)

with open(os.path.join(base_dir, "data", "analysis_summary.json"), "r") as f:
    S = json.load(f)

df = pd.read_csv(os.path.join(base_dir, "data", "opentitan_prepared.csv"))
closed = df[df["entra_analisis"] == 1].copy()

# Strict BI Contraste Gris blue-only palette
NAVY = "#0F2944"
BLUE = "#0078D4"
MID_BLUE = "#005A9E"
CYAN = "#3BBBD0"
LIGHT_BLUE = "#A9D4F5"
SLATE = "#4B6070"
MUTED = "#7B8D9B"
GRID = "#DCE4EA"
BG = "#FFFFFF"

plt.rcParams.update({
    "font.family": "sans-serif",
    "font.sans-serif": ["IBM Plex Sans", "DejaVu Sans", "Liberation Sans", "Arial"],
    "axes.edgecolor": GRID,
    "axes.linewidth": 0.9,
    "axes.facecolor": BG,
    "figure.facecolor": BG,
    "text.color": NAVY,
    "axes.labelcolor": SLATE,
    "xtick.color": SLATE,
    "ytick.color": SLATE,
})

def clean_axes(ax):
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.grid(axis="y", color=GRID, linestyle="--", linewidth=0.7, alpha=0.8)
    ax.set_axisbelow(True)

# ---------------------------------------------------------
# CHART 1: Yearly Bug Volume & Multi-Label Component Slow Rates
# Chart 1 uses the same multi-label flags as the shuffle test.
# ---------------------------------------------------------
fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.6, 4.3), dpi=300, gridspec_kw={"width_ratios": [1.05, 1.15]})

yr_df = pd.DataFrame(S["yearly_stats"])
bars1 = ax1.bar(yr_df["year"].astype(str), yr_df["total_all"], color=[BLUE if y in (2021, 2022) else LIGHT_BLUE for y in yr_df["year"]], width=0.62, edgecolor="none")
clean_axes(ax1)
ax1.set_title("OpenTitan Bug Volume by Filing Year (n = 628)", fontsize=11, fontweight="bold", color=NAVY, loc="left", pad=12)
ax1.set_ylabel("Filed Type:Bug Issues", fontsize=9.5, color=SLATE)
ax1.set_ylim(0, 265)
for b, val in zip(bars1, yr_df["total_all"]):
    ax1.text(b.get_x() + b.get_width()/2, val + 5, f"{val}", ha="center", va="bottom", fontsize=8.5, fontweight="bold", color=NAVY)
ax1.annotate("2021-2022 filing peak\n(410 bugs, 65.3%)", xy=(3, 227), xytext=(3.5, 225),
             fontsize=8, color=MID_BLUE, fontweight="bold",
             arrowprops=dict(arrowstyle="->", color=MID_BLUE, lw=1.0),
             ha="left", va="center")

# Right: multi-label flags matching shuffle_1000
ml_df = pd.DataFrame(S["component_multilabel_stats"]).copy()
shuffle = S["stat_tests"]["shuffle_1000"]
ml_df["verdict"] = ml_df["component"].map(lambda c: shuffle[f"Component:{c}"]["verdict"])
ml_df["n"] = ml_df["component"].map(lambda c: shuffle[f"Component:{c}"]["n"])
ml_df["slow_30d_pct"] = ml_df["component"].map(lambda c: shuffle[f"Component:{c}"]["obs_rate_pct"])
ml_df = ml_df.sort_values("slow_30d_pct", ascending=True)
colors_c = [NAVY if c in ("DV", "Tooling") else (BLUE if c == "Software" else CYAN) for c in ml_df["component"]]
y_pos = np.arange(len(ml_df))
bars2 = ax2.barh(y_pos, ml_df["slow_30d_pct"], color=colors_c, height=0.58)
ax2.axvline(S["overall_res"]["slow_30d_rate_pct"], color=MID_BLUE, linestyle="--", linewidth=1.2, label=f"Overall closed avg ({S['overall_res']['slow_30d_rate_pct']:.2f}%)")
ax2.set_yticks(y_pos)
ax2.set_yticklabels([f"{r['component']} (n={int(r['n'])})" for _, r in ml_df.iterrows()], fontsize=9)
ax2.set_xlim(0, 68)
ax2.spines["top"].set_visible(False)
ax2.spines["right"].set_visible(False)
ax2.grid(axis="x", color=GRID, linestyle="--", linewidth=0.7, alpha=0.8)
ax2.set_axisbelow(True)
ax2.set_xlabel("% of Closed Bugs Taking > 30 Days", fontsize=9.5, color=SLATE)
ax2.set_title("Slow Rate by Multi-Label Component Flag", fontsize=11, fontweight="bold", color=NAVY, loc="left", pad=12)
for b, (_, r) in zip(bars2, ml_df.iterrows()):
    tag = f" [{r['verdict']}]"
    ax2.text(r["slow_30d_pct"] + 1.0, b.get_y() + b.get_height()/2, f"{r['slow_30d_pct']:.1f}%{tag}", va="center", ha="left", fontsize=8.0, fontweight="bold", color=NAVY)
ax2.legend(loc="lower right", frameon=True, facecolor=BG, edgecolor=GRID, fontsize=8)

plt.tight_layout(pad=1.6)
plt.savefig(os.path.join(chart_dir, "chart1_volume_and_components.png"), dpi=300)
plt.close()

# ---------------------------------------------------------
# CHART 2: Closed vs Kaplan-Meier Priority Times & DV vs RTL
# ---------------------------------------------------------
fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.6, 4.3), dpi=300, gridspec_kw={"width_ratios": [1.15, 1.0]})

km_prio = pd.DataFrame(S["kaplan_meier"]["by_priority"])
km_prio = km_prio[km_prio["priority"].isin(["P0", "P1", "P2", "P3", "Unlabeled"])].copy()
x = np.arange(len(km_prio))
w = 0.36
b_closed = ax1.bar(x - w/2, km_prio["closed_median_days"], width=w, color=BLUE, label="Closed-bug median")
b_km = ax1.bar(x + w/2, km_prio["km_median_days"], width=w, color=NAVY, label="KM median (open censored)")
ax1.set_yscale("log")
ax1.set_ylim(1, 3500)
clean_axes(ax1)
ax1.set_xticks(x)
ax1.set_xticklabels([f"{r['priority']}\n(n={int(r['n'])})" for _, r in km_prio.iterrows()], fontsize=8.5)
ax1.set_ylabel("Median Days (Log Scale)", fontsize=9.5, color=SLATE)
p_disp = S["stat_tests"]["kruskal_priorities"]["p_display"]
ax1.set_title(f"Closed vs KM Median by Priority (Kruskal-Wallis p {p_disp})", fontsize=10.4, fontweight="bold", color=NAVY, loc="left", pad=12)
for b in b_closed:
    h = b.get_height()
    ax1.text(b.get_x() + b.get_width()/2, h * 1.15, f"{h:.0f}d" if h >= 10 else f"{h:.1f}d", ha="center", va="bottom", fontsize=7.6, fontweight="bold", color=MID_BLUE)
for b in b_km:
    h = b.get_height()
    ax1.text(b.get_x() + b.get_width()/2, h * 1.15, f"{h:.0f}d" if h >= 10 else f"{h:.1f}d", ha="center", va="bottom", fontsize=7.6, fontweight="bold", color=NAVY)
ax1.legend(loc="upper left", frameon=True, facecolor=BG, edgecolor=GRID, fontsize=8.0)

# Right: DV vs RTL-only percentiles (Median, P75, P90)
dv_days = closed[closed["is_dv"] == 1]["res_days"]
rtl_days = closed[(closed["is_rtl"] == 1) & (closed["is_dv"] == 0)]["res_days"]
metrics_lbl = ["Median\n(P50)", "75th Pct\n(P75)", "90th Pct\n(P90)"]
dv_vals = [dv_days.median(), dv_days.quantile(0.75), dv_days.quantile(0.90)]
rtl_vals = [rtl_days.median(), rtl_days.quantile(0.75), rtl_days.quantile(0.90)]
x2 = np.arange(len(metrics_lbl))
b_r = ax2.bar(x2 - w/2, rtl_vals, width=w, color=CYAN, label=f"RTL-Only (n={len(rtl_days)})")
b_d = ax2.bar(x2 + w/2, dv_vals, width=w, color=NAVY, label=f"DV Bugs (n={len(dv_days)})")
clean_axes(ax2)
ax2.set_xticks(x2)
ax2.set_xticklabels(metrics_lbl, fontsize=9)
ax2.set_ylim(0, 315)
ax2.set_ylabel("Resolution Time (Days)", fontsize=9.5, color=SLATE)
dv_p = S["stat_tests"]["mannwhitney_dv_vs_rtl_only"]["p_display"]
ax2.set_title(f"DV vs. RTL-Only Closed Times (Mann-Whitney p = {dv_p})", fontsize=10.4, fontweight="bold", color=NAVY, loc="left", pad=12)
for b in b_r:
    h = b.get_height()
    ax2.text(b.get_x() + b.get_width()/2, h + 5, f"{h:.1f}d", ha="center", va="bottom", fontsize=8.5, fontweight="bold", color=MID_BLUE)
for b in b_d:
    h = b.get_height()
    ax2.text(b.get_x() + b.get_width()/2, h + 5, f"{h:.1f}d", ha="center", va="bottom", fontsize=8.5, fontweight="bold", color=NAVY)
ax2.legend(loc="upper left", frameon=True, facecolor=BG, edgecolor=GRID, fontsize=8.2)

plt.tight_layout(pad=1.6)
plt.savefig(os.path.join(chart_dir, "chart2_resolution_bottlenecks.png"), dpi=300)
plt.close()

# ---------------------------------------------------------
# CHART 3: SoC IP Domain & Individual IP Block Defect Hotspots
# ---------------------------------------------------------
fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.6, 4.3), dpi=300, gridspec_kw={"width_ratios": [0.95, 1.2]})

dom_df = pd.DataFrame(S["ip_domain_stats"])
dom_sub = dom_df[~dom_df["ip_domain"].isin(["System / Unscoped", "Other IP"])].sort_values("total_all", ascending=True)
y_d = np.arange(len(dom_sub))
bars_d = ax1.barh(y_d, dom_sub["total_all"], color=[CYAN if r["slow_30d_pct"] < 35 else (BLUE if r["slow_30d_pct"] < 45 else NAVY) for _, r in dom_sub.iterrows()], height=0.55)
ax1.set_yticks(y_d)
ax1.set_yticklabels(dom_sub["ip_domain"], fontsize=9)
ax1.set_xlim(0, 118)
ax1.spines["top"].set_visible(False)
ax1.spines["right"].set_visible(False)
ax1.grid(axis="x", color=GRID, linestyle="--", linewidth=0.7, alpha=0.8)
ax1.set_axisbelow(True)
ip_n = S["ip_label_period"]["ip_tagged_n"]
ax1.set_xlabel(f"IP-Tagged Bug Count (n = {ip_n}; IP labels from {S['ip_label_period']['first_ip_tagged_created']})", fontsize=8.4, color=SLATE)
ax1.set_title("Defects by SoC IP Domain (with Median Days)", fontsize=10.8, fontweight="bold", color=NAVY, loc="left", pad=12)
for b, (_, r) in zip(bars_d, dom_sub.iterrows()):
    ax1.text(r["total_all"] + 1.8, b.get_y() + b.get_height()/2, f"{r['total_all']} bugs  ({r['median_days']:.0f}d med)", va="center", ha="left", fontsize=8.3, fontweight="bold", color=NAVY)

ip_df = pd.DataFrame(S["top_ips"]).head(10).iloc[::-1]
y_i = np.arange(len(ip_df))
ip_colors = [NAVY if r["slow_30d_pct"] >= 50 else (BLUE if r["slow_30d_pct"] >= 35 else CYAN) for _, r in ip_df.iterrows()]
bars_i = ax2.barh(y_i, ip_df["total_all"], color=ip_colors, height=0.62)
ax2.set_yticks(y_i)
ax2.set_yticklabels([f"{r['ip']} (n={int(r['n'])})" for _, r in ip_df.iterrows()], fontsize=8.2, family="monospace")
ax2.set_xlim(0, 28.5)
ax2.spines["top"].set_visible(False)
ax2.spines["right"].set_visible(False)
ax2.grid(axis="x", color=GRID, linestyle="--", linewidth=0.7, alpha=0.8)
ax2.set_axisbelow(True)
ax2.set_xlabel("Filed Type:Bug Issues", fontsize=9, color=SLATE)
ax2.set_title("Top 10 IP Blocks (n shown; IP labels from 2021-03-01)", fontsize=10.4, fontweight="bold", color=NAVY, loc="left", pad=12)
for b, (_, r) in zip(bars_i, ip_df.iterrows()):
    ax2.text(r["total_all"] + 0.4, b.get_y() + b.get_height()/2, f"{int(r['n'])}  ({r['median_days']:.0f}d med, {r['slow_30d_pct']:.0f}% >30d)", va="center", ha="left", fontsize=7.6, color=NAVY)
legend_els = [
    Patch(facecolor=NAVY, label=">=50% slow (>30d)"),
    Patch(facecolor=BLUE, label="35%-49% slow"),
    Patch(facecolor=CYAN, label="<35% slow"),
]
ax2.legend(handles=legend_els, loc="lower right", frameon=True, facecolor=BG, edgecolor=GRID, fontsize=7.6)

plt.tight_layout(pad=1.6)
plt.savefig(os.path.join(chart_dir, "chart3_ip_hotspots.png"), dpi=300)
plt.close()

# ---------------------------------------------------------
# CHART 4: With-priority vs without-priority CV models
# ---------------------------------------------------------
fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.6, 4.3), dpi=300, gridspec_kw={"width_ratios": [1.1, 1.0]})

m_names = ["Extra Trees", "Random Forest", "Logistic Reg.", "Grad. Boosting"]
m_keys = ["Extra Trees", "Random Forest", "Logistic Regression", "Gradient Boosting"]
auc_prio = [S["ml_cv_with_priority"][k]["roc_auc"] for k in m_keys]
auc_noprio = [S["ml_cv_without_priority"][k]["roc_auc"] for k in m_keys]
xm = np.arange(len(m_names))
w = 0.35
b1 = ax1.bar(xm - w/2, auc_prio, width=w, color=NAVY, label="With snapshot priority (5-Fold CV)")
b2 = ax1.bar(xm + w/2, auc_noprio, width=w, color=CYAN, label="Without priority (5-Fold CV)")
ax1.axhline(0.50, color=MUTED, linestyle=":", linewidth=1.1, label="Random Baseline (0.50)")
clean_axes(ax1)
ax1.set_xticks(xm)
ax1.set_xticklabels(m_names, fontsize=8.8)
ax1.set_ylim(0.42, 0.74)
ax1.set_ylabel("5-Fold Stratified CV ROC-AUC", fontsize=9.5, color=SLATE)
ax1.set_title("Triage Models With and Without Priority Labels", fontsize=10.6, fontweight="bold", color=NAVY, loc="left", pad=12)
for b in b1:
    h = b.get_height()
    ax1.text(b.get_x() + b.get_width()/2, h + 0.006, f"{h:.3f}", ha="center", va="bottom", fontsize=8.2, fontweight="bold", color=NAVY)
for b in b2:
    h = b.get_height()
    ax1.text(b.get_x() + b.get_width()/2, h + 0.006, f"{h:.3f}", ha="center", va="bottom", fontsize=8.2, fontweight="bold", color=MID_BLUE)
ax1.legend(loc="upper right", frameon=True, facecolor=BG, edgecolor=GRID, fontsize=7.4)

tiers = pd.DataFrame(S["tiers_with_priority"])
best = S["best_with_prio_by_auc"]
lift = S["ml_cv_with_priority"][best]["top20_lift"]
t_labels = [
    f"High Risk\n(Top 20%, n={int(tiers.iloc[0]['n'])})",
    f"Medium Risk\n(Next 30%, n={int(tiers.iloc[1]['n'])})",
    f"Low Risk\n(Bottom 50%, n={int(tiers.iloc[2]['n'])})",
]
t_colors = [NAVY, BLUE, LIGHT_BLUE]
bt = ax2.bar(t_labels, tiers["actual_slow_pct"], color=t_colors, width=0.52)
ax2.axhline(S["overall_res"]["slow_30d_rate_pct"], color=MID_BLUE, linestyle="--", linewidth=1.3, label=f"Base Slow Rate ({S['overall_res']['slow_30d_rate_pct']:.2f}%)")
clean_axes(ax2)
ax2.set_ylim(0, 63)
ax2.set_ylabel("Actual Slow-Bug Rate (>30 Days, %)", fontsize=9.5, color=SLATE)
ax2.set_title(f"{best} Out-of-Fold Tiers ({lift:.2f}x Top-20% Lift)", fontsize=10.6, fontweight="bold", color=NAVY, loc="left", pad=12)
for b, (_, r) in zip(bt, tiers.iterrows()):
    h = r["actual_slow_pct"]
    ax2.text(b.get_x() + b.get_width()/2, h + 1.5, f"{h:.1f}%\n({int(r['slow_captured'])} bugs)", ha="center", va="bottom", fontsize=8.5, fontweight="bold", color=NAVY)
ax2.legend(loc="upper right", frameon=True, facecolor=BG, edgecolor=GRID, fontsize=8)

plt.tight_layout(pad=1.6)
plt.savefig(os.path.join(chart_dir, "chart4_ml_triage_performance.png"), dpi=300)
plt.close()

# ---------------------------------------------------------
# CHART 5: Associations & same-model CV vs temporal holdout
# ---------------------------------------------------------
fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.6, 4.3), dpi=300, gridspec_kw={"width_ratios": [1.1, 1.0]})

label_map = {
    "cat__priority_P3": "Priority: P3 (Low Urgency)",
    "txt__otbn dv": "Text: 'otbn dv'",
    "txt__verilator": "Text: 'verilator'",
    "txt__fix": "Text: 'fix'",
    "cat__ip_domain_Clock, Power & Top": "Domain: Clock/Power/Top",
    "cat__priority_P2": "Priority: P2",
    "txt__flash_ctrl": "Text: 'flash_ctrl'",
    "cat__priority_P0": "Priority: P0 (Blocker)",
    "txt__otp_ctrl": "Text: 'otp_ctrl'",
    "txt__missing": "Text: 'missing'",
    "cat__priority_Unlabeled": "Priority: Unlabeled",
}
pos_d = S["lr_top_associations"]["higher_slow_score"][:5]
neg_d = S["lr_top_associations"]["lower_slow_score"][:5]
assocs = []
for d in neg_d[::-1] + pos_d:
    lbl = label_map.get(d["feature"], d["feature"].replace("txt__", "Text: ").replace("cat__", ""))
    assocs.append((lbl, d["coef"]))
d_df = pd.DataFrame(assocs, columns=["label", "coef"]).sort_values("coef", ascending=True)
y_dr = np.arange(len(d_df))
dr_cols = [NAVY if v > 0 else CYAN for v in d_df["coef"]]
ax1.barh(y_dr, d_df["coef"], color=dr_cols, height=0.6)
ax1.axvline(0, color=SLATE, linewidth=0.9)
ax1.set_yticks(y_dr)
ax1.set_yticklabels(d_df["label"], fontsize=8.3)
ax1.set_xlim(-1.22, 1.25)
ax1.spines["top"].set_visible(False)
ax1.spines["right"].set_visible(False)
ax1.grid(axis="x", color=GRID, linestyle="--", linewidth=0.7, alpha=0.8)
ax1.set_axisbelow(True)
ax1.set_xlabel("Standardized Log-Odds Coefficient (+ higher slow score)", fontsize=8.8, color=SLATE)
ax1.set_title("Features Associated with Slow-Score (Logistic Regression)", fontsize=10.2, fontweight="bold", color=NAVY, loc="left", pad=12)
for i, v in enumerate(d_df["coef"]):
    if v >= 0:
        ax1.text(v + 0.04, i, f"+{v:.2f}", va="center", ha="left", fontsize=7.8, fontweight="bold", color=NAVY)
    else:
        ax1.text(v - 0.04, i, f"{v:.2f}", va="center", ha="right", fontsize=7.8, fontweight="bold", color=MID_BLUE)

# Right: each model compared against itself, CV vs temporal holdout
pairs = [
    ("Extra Trees\nwith priority", "Extra Trees", "with_priority"),
    ("Extra Trees\nwithout priority", "Extra Trees", "without_priority"),
    ("Random Forest\nwith priority", "Random Forest", "with_priority"),
    ("Random Forest\nwithout priority", "Random Forest", "without_priority"),
]
cv_vals = []
te_vals = []
labels = []
for lab, model, mode in pairs:
    cv_block = S["ml_cv_with_priority"] if mode == "with_priority" else S["ml_cv_without_priority"]
    cv_vals.append(cv_block[model]["roc_auc"])
    te_vals.append(S["temporal_holdout"]["results"][mode][model]["roc_auc"])
    labels.append(lab)

yt = np.arange(len(labels))
h = 0.36
ax2.barh(yt + h/2, cv_vals, height=h, color=NAVY, label="5-Fold CV (same model)")
ax2.barh(yt - h/2, te_vals, height=h, color=CYAN, label="Temporal holdout 2022-2026")
ax2.axvline(0.50, color=MUTED, linestyle=":", linewidth=1.2, label="Random (0.50)")
ax2.set_yticks(yt)
ax2.set_yticklabels(labels, fontsize=8.0)
ax2.set_xlim(0.40, 0.82)
ax2.spines["top"].set_visible(False)
ax2.spines["right"].set_visible(False)
ax2.grid(axis="x", color=GRID, linestyle="--", linewidth=0.7, alpha=0.8)
ax2.set_axisbelow(True)
ax2.set_xlabel("ROC-AUC Score", fontsize=9, color=SLATE)
ax2.set_title("Same-Model CV vs Temporal Holdout", fontsize=10.6, fontweight="bold", color=NAVY, loc="left", pad=12)
for i, (cv, te) in enumerate(zip(cv_vals, te_vals)):
    ax2.text(cv + 0.006, i + h/2, f"{cv:.3f}", va="center", ha="left", fontsize=7.6, fontweight="bold", color=NAVY)
    ax2.text(te + 0.006, i - h/2, f"{te:.3f}", va="center", ha="left", fontsize=7.6, fontweight="bold", color=MID_BLUE)
ax2.legend(loc="upper center", bbox_to_anchor=(0.50, -0.18), ncol=3, frameon=True, facecolor=BG, edgecolor=GRID, fontsize=7.2)

plt.tight_layout(pad=1.6)
plt.savefig(os.path.join(chart_dir, "chart5_devils_advocate_audit.png"), dpi=300)
plt.close()

print("CHARTS_OK")
