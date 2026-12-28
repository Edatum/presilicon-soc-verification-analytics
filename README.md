# Pre-Silicon SoC Verification & Hardware Bug Triage Analytics (OpenTitan)

An analysis of the complete census of public OpenTitan hardware and verification bugs, measuring where bug closure slows down and testing whether slow bugs can be flagged at filing time.

**Decision this analysis enables:** where a verification team should focus debug capacity, and whether a triage score based only on information known at filing is reliable enough to prioritize the bug queue.

**[View Visual Case Study in Notion](https://app.notion.com/p/443713db3510816e82a4c48ced7ce318)** · **[Full EdoAnalytics Portfolio](https://app.notion.com/p/43a713db3510814eb1dae7df923ae284)**

---

## Headline KPIs

| KPI | Definition | Calculation base | Verified value | Source |
| --- | --- | --- | --- | --- |
| Median resolution time | Median days from bug creation to closure | 596 closed bugs out of 628 total Type:Bug issues, 2019-03-22 to 2026-12-22 | **9.96 days** (P90 320.25 days) | [data/analysis_summary.json](data/analysis_summary.json) → overall_res |
| Slow-closure rate | Share of closed bugs that took more than 30 days to close | 596 closed bugs | **33.56%** (200 bugs) | data/analysis_summary.json → overall_res |
| DV vs. RTL-only median | Median resolution days for DV-labeled bugs vs. RTL-only bugs | 93 DV bugs and 255 RTL-only bugs; Mann-Whitney U test | **15.79 vs. 8.31 days** (p = 0.0094) | data/analysis_summary.json → stat_tests |
| Triage model lift | Precision in the top 20% highest-risk bugs divided by the overall slow-bug rate | 5-fold stratified CV, Extra Trees with priority labels, leak-free features | **1.49x** (ROC-AUC 0.6589) | data/analysis_summary.json → ml_cv_with_priority |

## Business and Engineering Problem

Pre-silicon verification consumes a large share of SoC schedules, and bugs that stay open for a long time delay tape-out readiness. This project identifies which components, priorities, and IP blocks are linked to slow closure, and tests whether a model can flag slow bugs (more than 30 days) using only information available when the bug is filed.

**Data.** Complete census of Type:Bug issues in [lowRISC/opentitan](https://github.com/lowRISC/opentitan) (Apache-2.0), collected from the GitHub REST API on 2026-12-27. Pull requests were excluded. There are 628 bugs: 596 closed and 32 open. Details are in [sources.md](sources.md).

## Observed Findings

- Closure times are skewed: the median is 9.96 days, but the P90 is 320.25 days, so medians alone hide long tails.
- DV bugs close more slowly than RTL-only bugs (median 15.79 vs. 8.31 days, Mann-Whitney p = 0.0094). Tooling has the longest P90 at 838.77 days.
- P2/P3 bugs have a median of 73.09 days versus 10.99 days for P0/P1 (Mann-Whitney p < 0.001).
- Crypto & Security is the largest IP domain by bug count (80 bugs), and Clock, Power & Top has the highest slow-closure rate among domains (52.4%). At block level, entropy_src has the longest median closure (149.22 days).
- The best leak-free model, Extra Trees with priority labels, reaches ROC-AUC 0.6589. Its top-20% queue (120 bugs) captures 60 slow bugs at 50.0% precision.
- Without priority labels, ROC-AUC falls to 0.6070.

![Resolution time by priority and DV vs RTL-only bottleneck](charts/chart2_resolution_bottlenecks.png)

![Leak-free bug triage models and out-of-fold triage tiers](charts/chart4_ml_triage_performance.png)

## Scope, Assumptions & Limitations (What This Analysis Does Not Say)

**Observed facts.** All KPI values come from data/analysis_summary.json, which is reproduced exactly by re-running [analyze_verification.py](analyze_verification.py).

**Assumptions and analyst criteria.**
- "Slow" is defined as more than 30 days to closure; a different threshold would change the rates.
- Component and priority groups come from GitHub labels, and many bugs are unlabeled (369 bugs have no priority label).

**What the data does not contain.**
- Active engineering hours or simulator compute cost: GitHub timestamps measure calendar time only.
- Internal severity, root cause, or tape-out impact.

**Method caveats.**
- On a temporal holdout (train on 306 earlier bugs, test on 290 later bugs), ROC-AUC drops to 0.5395, close to random. The model does not hold up across the 2021/2022 shift in the project.
- OpenTitan is one open-source project and may not represent commercial SoC verification flows.

**Hypotheses to test, not guaranteed outcomes.** Requiring priority and IP metadata at filing, retraining a triage score on a rolling quarterly window, and tracking P75/P90 closure times are hypotheses to validate on internal SoC bug-tracker data.

## Repository Structure

~~~text
presilicon-soc-verification-analytics/
├── README.md
├── presilicon_verification_analytics.ipynb     # Executed analysis notebook with outputs
├── analyze_verification.py                     # Audit, resolution statistics, tests, triage models
├── make_charts.py                              # Builds the 5 BI charts
├── fetch_opentitan.py                          # Collects Type:Bug issues from the GitHub API
├── fetch_extra.py                              # Additional API collection queries
├── build_notebook.py                           # Rebuilds the notebook from data/nb_cells_spec.json
├── build_deck.py                               # Rebuilds the PowerPoint deck
├── sources.md                                  # Collection rules and dataset notes
├── requirements.txt
├── .gitignore
├── data/
│   ├── opentitan_verification_issues.csv       # 628 bugs, no contributor identifiers
│   ├── opentitan_prepared.csv                  # Prepared modeling table
│   ├── oof_predictions.csv                     # Out-of-fold triage scores
│   ├── analysis_summary.json                   # All reported metrics
│   ├── nb_cells_spec.json                      # Notebook cell specification
│   └── raw_pages/                              # Raw public GitHub API snapshots (31 JSON files)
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

OpenTitan open-source silicon Root of Trust, lowRISC/opentitan, https://github.com/lowRISC/opentitan, licensed under Apache-2.0, accessed through the GitHub REST API. The analytical CSV stores no contributor usernames or personal identifiers. Used for educational portfolio purposes.

---

**Eduardo Santos Flores** · EdoAnalytics · [LinkedIn](https://www.linkedin.com/in/biengineer) · [Notion Portfolio](https://app.notion.com/p/43a713db3510814eb1dae7df923ae284)
