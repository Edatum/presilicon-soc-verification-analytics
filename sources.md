# Data Sources and Verification Log

## Primary Dataset
- **Source:** OpenTitan open-source silicon Root-of-Trust repository (`lowRISC/opentitan`)
- **Repository URL:** https://github.com/lowRISC/opentitan
- **License:** Apache-2.0
- **API Endpoint:** GitHub REST API v3 (`https://api.github.com/repos/lowRISC/opentitan/issues?labels=Type:Bug&state=all&per_page=100`)
- **Collection Date:** 2026-12-27
- **Raw Archive:** `data/raw_pages/*.json` (complete JSON snapshots saved before parsing)

## Census & Filtering Rules
- **Population:** Complete census of all `Type:Bug` GitHub issues in `lowRISC/opentitan` as of 2026-12-27.
- **Pull Request Exclusion:** GitHub's `/issues` endpoint returns pull requests alongside issues. Every record containing a `pull_request` object was excluded before saving `data/opentitan_verification_issues.csv`.
- **Total Verified Unique Bugs:** 628 real hardware and verification bugs spanning 2019-03-22 through 2026-12-22.
- **Closed Bugs Analyzed for Resolution Time:** 596 closed issues (589 `completed`, 7 `not_planned`, 0 negative durations).
- **Open Backlog:** 32 open issues kept in the dataset and excluded from closed-duration modeling via `entra_analisis = 0`.

## Privacy & Ethics
- No contributor usernames, emails, or personal identifiers were stored in the analytical CSV or presented in any chart, notebook, or slide.
