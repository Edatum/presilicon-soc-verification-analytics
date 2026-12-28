# Pre-Silicon SoC Verification & Hardware Bug Triage Analytics (OpenTitan)

An analysis of the complete census of public OpenTitan hardware and verification bugs, measuring where bug closure slows down and testing whether slow bugs can be flagged from snapshot labels and filing text.

**Decision this analysis enables:** where a verification team should focus debug capacity, and whether a triage score based on snapshot labels plus filing text is reliable enough to prioritize the bug queue.

[View Visual Case Study in Notion](https://eduardosafe.notion.site/Pre-Silicon-SoC-Verification-Hardware-Bug-Triage-Analytics-OpenTitan-443713db3510816e82a4c48ced7ce318) · [Full EdoAnalytics Portfolio](https://eduardosafe.notion.site/Portfolio-Eduardo-Santos-Flores-43a713db3510814eb1dae7df923ae284)

---

## Headline KPIs

| KPI | Definition | Calculation base | Verified value | Source |
| --- | --- | --- | --- | --- |
| Median resolution time | Median days from bug creation to closure | 596 closed bugs out of 628 total Type:Bug issues, 2019-03-22 to 2026-12-22 | **9.96 days** (P90 320.25 days) | [data/analysis_summary.json](data/analysis_summary.json) → overall_res |
| Kaplan-Meier median | KM median days, open bugs right-censored on 2026-12-27 | 628 bugs: 596 closed events, 32 censored | **10.99 days** (KM P90 463.37 days) | data/analysis_summary.json → kaplan_meier.overall |
| Slow-closure rate | Share of closed bugs that took more than 30 days to close | 596 closed bugs | **33.56%** (200 bugs) | data/analysis_summary.json → overall_res |
| KM survival past 30 days | Kaplan-Meier share still open after 30 days | 628 bugs, 32 right-censored | **36.4%** | data/analysis_summary.json → kaplan_meier.overall |
| DV vs. RTL-only median | Median resolution days for DV-labeled bugs vs. RTL-only bugs | 93 DV bugs and 255 RTL-only bugs; Mann-Whitney U test | **15.79 vs. 8.31 days** (p = 0.0094) | data/analysis_summary.json → stat_tests |
| Triage model lift | Precision in the top 20% highest-risk bugs divided by the overall slow-bug rate | 5-fold stratified CV, Extra Trees with snapshot priority labels | **1.49x** (ROC-AUC 0.6589) | data/analysis_summary.json → ml_cv_with_priority |
| Without-priority CV AUC | Extra Trees 5-fold ROC-AUC with priority labels removed | 596 closed bugs | **0.607** | data/analysis_summary.json → ml_cv_without_priority |

## Business and Engineering Problem

Pre-silicon verification consumes a large share of SoC schedules, and bugs that stay open for a long time are associated with later tape-out readiness reviews. This project identifies which components, priorities, and IP blocks are linked to slow closure, and tests whether a model can flag slow bugs (more than 30 days) using snapshot labels and filing text.

**Data.** Complete census of Type:Bug issues in [lowRISC/opentitan](https://github.com/lowRISC/opentitan) (Apache-2.0), collected from the GitHub REST API on 2026-12-27. Pull requests were excluded. There are 628 bugs: 596 closed and 32 open. Details are in [sources.md](sources.md).

## Observed Findings

- Closure times are skewed: the closed-bug median is 9.96 days, but the closed-bug P90 is 320.25 days. Kaplan-Meier estimates that include the 32 open bugs raise the median to 10.99 days and the P90 to 463.37 days.
- Of the 32 open bugs, 22 were already older than 30 days and 21 were older than 1 year on 2026-12-27. Closed-only metrics therefore understate the remaining tail.
- DV bugs close more slowly than RTL-only bugs (median 15.79 vs. 8.31 days, Mann-Whitney p = 0.0094). Tooling closed-bug P90 is 838.77 days; Tooling KM P90 is 1600.96 days.
- P2/P3 bugs have a median of 73.09 days versus 10.99 days for P0/P1 (Mann-Whitney p < 0.001). The P3 vs P0 median gap is 619.59 vs 0.69 days for bugs created on or before 2021 (n=12 and n=13) and 126.41 vs 12.09 days for bugs created in 2022 or later (n=8 and n=10).
- Crypto & Security is the largest IP domain by bug count (80 bugs). Clock, Power & Top has the highest slow-closure rate among domains (52.4%). At block level, `entropy_src` has n=12 and the longest median closure (149.22 days). `IP:` labels start on 2021-03-01.
- Extra Trees with snapshot priority labels reaches 5-fold CV ROC-AUC 0.6589. Without priority labels, ROC-AUC is 0.607. On the 2022-2026 temporal holdout, Extra Trees AUC is 0.5292 with priority (95% CI 0.4680 to 0.5999) and 0.4944 without priority (95% CI 0.4329 to 0.5648). Random Forest holdout AUC is 0.5395 with priority and 0.4848 without priority.

![Resolution time by priority and DV vs RTL-only bottleneck](charts/chart2_resolution_bottlenecks.png)

![Triage models with and without priority labels](charts/chart4_ml_triage_performance.png)

## Closed-Bug Metrics and Kaplan-Meier Estimates

Closed-bug metrics use only the 596 closed issues. Kaplan-Meier estimates treat the 32 open bugs as right-censored on 2026-12-27.

| Group | Closed median | KM median | Closed P90 | KM P90 | KM still open after 30d |
| --- | --- | --- | --- | --- | --- |
| Overall | 9.96 d | 10.99 d | 320.25 d | 463.37 d | 36.4% |
| Tooling | 9.39 d | 16.48 d | 838.77 d | 1600.96 d | 46.4% |
| DV | 15.64 d | 18.27 d | 260.52 d | 475.23 d | 45.3% |
| RTL | 8.22 d | 8.96 d | 186.33 d | 225.01 d | 26.5% |
| 2023 filings | 69.50 d | 98.98 d | 309.44 d | 402.32 d | 63.4% |
| 2024 filings | 57.06 d | 72.95 d | 420.06 d | not reached | 63.3% |
| 2025 filings | 5.09 d | 10.03 d | 29.50 d | not reached | 50.0% |
| 2026 filings | 21.07 d | 312.16 d | 229.92 d | 312.16 d | 86.7% |

## Model Scores With and Without Priority

`priority`, `comp_group`, `ip_domain`, `is_dv`, and `is_rtl` come from the current GitHub snapshot labels (2026-12-27). They are not guaranteed filing-time labels. Many priority labels are applied more than 24 hours after issue creation or revised later.

Preprocessing-leak-free pipeline (excluding post-close fields like comments, assignees, updated_at, state_reason); current snapshot labels carry triage-time leakage risk, so both with-priority and without-priority models are reported.

| Model | CV AUC with priority | CV AUC without priority | Holdout AUC with priority | Holdout AUC without priority | Holdout top-20% lift with priority | Holdout top-20% lift without priority |
| --- | --- | --- | --- | --- | --- | --- |
| Extra Trees | 0.6589 | 0.607 | 0.5292 (CI 0.4680-0.5999) | 0.4944 (CI 0.4329-0.5648) | 0.98 | 1.03 |
| Random Forest | 0.6465 | 0.5904 | 0.5395 (CI 0.4783-0.6112) | 0.4848 (CI 0.4232-0.5519) | 0.93 | 0.88 |

Out-of-time top-20% lift is below 1.0 for Extra Trees and Random Forest with priority. A weekly top-20% flag is a hypothesis to test only after a rolling-window evaluation shows positive lift with verified filing-time labels.

## Scope, Assumptions & Limitations (What This Analysis Does Not Say)

**Observed facts.** All KPI values come from data/analysis_summary.json, which is reproduced exactly by re-running [analyze_verification.py](analyze_verification.py).

**Assumptions and analyst criteria.**
- "Slow" is defined as more than 30 days to closure. On closed bugs, the slow rate is 43.96% at 14 days, 33.56% at 30 days, 26.17% at 60 days, and 22.65% at 90 days.
- Component and priority groups come from GitHub snapshot labels, and 369 bugs have no priority label.
- Chart 1 and the 1,000-shuffle test both use multi-label component flags (`is_dv`, `is_rtl`, `is_tooling`, `is_sw`). Software at 42.6% (n=47) is marked Possible chance.
- Primary components with fewer than 14 issues are grouped as Other. FPGA has n=14 and is kept.
- `flash_ctrl` is mapped to Crypto & Security because OpenTitan `flash_ctrl` implements scrambling, integrity, and key-manager paths.
- Issue #15052 carries both `Priority:P0` and `Priority:P2`. The first `Priority:*` label in the snapshot list is kept (`P0`).

**What the data does not contain.**
- Active engineering hours or simulator compute cost: GitHub timestamps measure calendar time only.
- Internal severity, root cause, or tape-out impact.
- Verified filing-time priority, component, or IP labels.

**Method caveats.**
- On a temporal holdout (train on 306 earlier bugs, test on 290 later bugs), Extra Trees ROC-AUC drops to 0.5292 with priority and 0.4944 without priority. The with-priority top-20% lift is 0.98.
- OpenTitan is one open-source project and may not represent commercial SoC verification flows.
- The later rise in closed-bug medians after 2022 is an observed pattern. A post-tapeout maintenance explanation is a hypothesis to validate.

**Hypotheses to test, not guaranteed outcomes.** Requiring priority and IP metadata at filing, retraining a triage score on a rolling quarterly window, and tracking P75/P90 closure times are hypotheses to validate on internal SoC bug-tracker data.

## Data Dictionary

Analytical table: `data/opentitan_verification_issues.csv` (30 columns).

| Column | Meaning |
| --- | --- |
| issue_number | GitHub issue number |
| state | `open` or `closed` at collection |
| state_reason | GitHub close reason (`completed`, `not_planned`, or empty) |
| created_at | Issue creation timestamp (UTC) |
| updated_at | Last update timestamp (UTC); excluded from models |
| closed_at | Close timestamp (UTC); empty if open |
| comments_count | Comment count at snapshot; excluded from models |
| assignee_count | Number of assignees at snapshot; excluded from models |
| has_milestone | 1 if a milestone is present |
| milestone | Milestone title, if any |
| labels_count | Number of labels on the snapshot |
| all_labels | Pipe-separated snapshot labels |
| primary_component | First `Component:*` label, or `Unlabeled` |
| all_components | Pipe-separated component labels |
| primary_ip | First `IP:*` label, or `None/System` |
| all_ips | Pipe-separated IP labels |
| priority | First `Priority:*` label, or `Unlabeled` |
| issue_types | Pipe-separated `Type:*` labels |
| is_dv | 1 if any component label is DV |
| is_rtl | 1 if any component label is RTL |
| is_sw | 1 if any component label is Software or SW |
| is_tooling | 1 if any component label is Tooling |
| is_fpga | 1 if any component label is FPGA |
| is_doc | 1 if any component label is Doc |
| title | Issue title |
| title_len | Character length of title |
| body_len | Character length of body |
| body_has_code_block | 1 if the body contains a fenced code block |
| body_has_link | 1 if the body contains `http` |
| html_url | Public GitHub issue URL |

## Repository Structure

~~~text
presilicon-soc-verification-analytics/
├── README.md
├── presilicon_verification_analytics.ipynb     # Executed analysis notebook with outputs
├── analyze_verification.py                     # Audit, resolution statistics, KM, tests, triage models
├── make_charts.py                              # Builds the 5 BI charts
├── fetch_opentitan.py                          # Collects Type:Bug issues from the GitHub API
├── fetch_extra.py                              # Additional API collection queries
├── build_notebook.py                           # Rebuilds the notebook from data/nb_cells_spec.json
├── build_deck.py                               # Rebuilds the PowerPoint deck
├── sources.md                                  # Collection rules, label timing, and decision log
├── requirements.txt
├── .gitignore
├── data/
│   ├── opentitan_verification_issues.csv       # 628 bugs, no contributor identifiers
│   ├── opentitan_prepared.csv                  # Prepared modeling table
│   ├── oof_predictions.csv                     # Out-of-fold triage scores
│   ├── analysis_summary.json                   # All reported metrics
│   ├── nb_cells_spec.json                      # Notebook cell specification
│   └── raw_pages/                              # Anonymized public GitHub API snapshots
├── charts/                                     # 5 BI charts (PNG)
├── Qualcomm_SoC_PreSilicon_Verification_Analytics_Eduardo_Santos.pptx
└── Qualcomm_SoC_PreSilicon_Verification_Analytics_Eduardo_Santos.pdf   # Executive presentation (9 slides)
~~~

## Tech Stack

Python, pandas, NumPy, SciPy (Mann-Whitney U, Kruskal-Wallis), scikit-learn (Extra Trees, Random Forest, Gradient Boosting, Logistic Regression, TF-IDF), Matplotlib, Jupyter Notebook, python-pptx. Executive presentation in PowerPoint and PDF.

## How to Run

~~~bash
git clone https://github.com/Edatum/presilicon-soc-verification-analytics.git
cd presilicon-soc-verification-analytics
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt

python analyze_verification.py   # reruns the analysis and rewrites data/analysis_summary.json
python make_charts.py            # rebuilds charts/
jupyter notebook presilicon_verification_analytics.ipynb
~~~

The scripts locate data/ and charts/ relative to their own folder. The notebook uses paths relative to the repository root, so start Jupyter from that folder. The fetch scripts re-download public GitHub data and are only needed to refresh the census.

## Data Source Attribution

OpenTitan open-source silicon Root of Trust, lowRISC/opentitan, https://github.com/lowRISC/opentitan, licensed under Apache-2.0, accessed through the GitHub REST API. The analytical CSV and published raw snapshots store no contributor usernames or personal identifiers. Used for educational portfolio purposes.

---

**Eduardo Santos Flores** · EdoAnalytics · [LinkedIn](https://www.linkedin.com/in/biengineer) · [Notion Portfolio](https://eduardosafe.notion.site/Portfolio-Eduardo-Santos-Flores-43a713db3510814eb1dae7df923ae284)
