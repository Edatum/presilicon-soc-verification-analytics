# Data Sources and Verification Log

## Primary Dataset
- **Source:** OpenTitan open-source silicon Root-of-Trust repository (`lowRISC/opentitan`)
- **Repository URL:** https://github.com/lowRISC/opentitan
- **License:** Apache-2.0
- **API Endpoint:** GitHub REST API v3 (`https://api.github.com/repos/lowRISC/opentitan/issues?labels=Type:Bug&state=all&per_page=100`)
- **Collection Date:** 2026-12-27
- **Raw Archive:** `data/raw_pages/*.json` (public GitHub API snapshots with contributor identity fields removed)

## Census & Filtering Rules
- **Population:** Complete census of all `Type:Bug` GitHub issues in `lowRISC/opentitan` as of 2026-12-27.
- **Pull Request Exclusion:** GitHub's `/issues` endpoint returns pull requests alongside issues. Every record containing a `pull_request` object was excluded before saving `data/opentitan_verification_issues.csv`.
- **Total Verified Unique Bugs:** 628 real hardware and verification bugs spanning 2019-03-22 through 2026-12-22.
- **Closed Bugs Analyzed for Resolution Time:** 596 closed issues (589 `completed`, 7 `not_planned`, 0 negative durations).
- **Open Backlog:** 32 open issues kept in the dataset. Closed-duration modeling uses `entra_analisis = 1`. Kaplan-Meier estimates treat the 32 open bugs as right-censored on 2026-12-27. Of those 32 open bugs, 22 were already older than 30 days and 21 were older than 1 year.

## Label Timing
- `priority`, `comp_group`, `ip_domain`, `is_dv`, and `is_rtl` come from the current GitHub snapshot labels collected on 2026-12-27.
- These fields are not guaranteed filing-time labels. Many priority labels are applied more than 24 hours after issue creation or revised later.
- Preprocessing-leak-free pipeline (excluding post-close fields like comments, assignees, updated_at, state_reason); current snapshot labels carry triage-time leakage risk, so both with-priority and without-priority models are reported.
- `IP:` labels appear on issues created from 2021-03-01 in this snapshot.

## Decision Log
- **30-day threshold:** A closed bug is marked slow when resolution time is more than 30 days. Sensitivity on the 596 closed bugs: 14 days = 43.96%, 30 days = 33.56%, 60 days = 26.17%, 90 days = 22.65%.
- **Component grouping `<14`:** Primary components with fewer than 14 issues are grouped as `Other`. FPGA has n=14 and is kept as its own group.
- **IP domain mapping:** `flash_ctrl` is mapped to Crypto & Security because OpenTitan `flash_ctrl` implements scrambling, integrity, and key-manager paths.
- **Dual-priority issue #15052:** The issue carries `Priority:P0` and `Priority:P2`. The first `Priority:*` label in the snapshot list is kept (`P0`).

## Privacy & Ethics
- Contributor identity fields (`user`, `assignee`, `assignees`, `closed_by`) were removed from the raw API snapshots before publication.
- No contributor usernames, emails, or personal identifiers are stored in the analytical CSV, raw snapshots, charts, notebook, or slides.
