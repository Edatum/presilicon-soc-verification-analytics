import glob
import json
import os
import time
import urllib.request
import pandas as pd

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
base_dir = BASE_DIR
raw_dir = os.path.join(base_dir, "data", "raw_pages")

headers = {
    "Accept": "application/vnd.github+json",
    "User-Agent": "EdoAnalytics-Portfolio-Research"
}

IDENTITY_KEYS = {"user", "assignee", "assignees", "closed_by", "creator", "performed_via_github_app"}

def strip_identity(obj):
    if isinstance(obj, list):
        return [strip_identity(x) for x in obj]
    if isinstance(obj, dict):
        return {k: strip_identity(v) for k, v in obj.items() if k not in IDENTITY_KEYS}
    return obj

def fetch_json(url):
    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=30) as resp:
        rem = resp.headers.get("X-RateLimit-Remaining")
        data = json.loads(resp.read().decode("utf-8"))
        return data, rem

# Fetch older Type:Bug issues (direction=asc, pages 1..6) and DV-specific Type:Bug issues (pages 1..4)
queries = [
    ("bugs_asc", "https://api.github.com/repos/lowRISC/opentitan/issues?labels=Type:Bug&state=all&direction=asc&per_page=100&page={p}", range(1, 7)),
    ("bugs_dv", "https://api.github.com/repos/lowRISC/opentitan/issues?labels=Type:Bug,Component:DV&state=all&per_page=100&page={p}", range(1, 5)),
    ("bugs_rtl", "https://api.github.com/repos/lowRISC/opentitan/issues?labels=Type:Bug,Component:RTL&state=all&per_page=100&page={p}", range(1, 5)),
]

for prefix, tpl, pages in queries:
    for p in pages:
        out_path = os.path.join(raw_dir, f"{prefix}_page_{p:02d}.json")
        if os.path.exists(out_path):
            continue
        url = tpl.format(p=p)
        try:
            data, rem = fetch_json(url)
            data = strip_identity(data)
            with open(out_path, "w", encoding="utf-8") as f:
                json.dump(data, f)
            non_pr = [x for x in data if "pull_request" not in x]
            print(f"{prefix} p{p:02d}: total={len(data)}, non_pr={len(non_pr)}, rem={rem}")
            if len(data) < 100:
                break
            time.sleep(0.2)
        except Exception as e:
            print(f"{prefix} p{p:02d} error: {e}")
            break

# Parse ALL saved raw JSON pages and deduplicate by issue_number
all_items = []
for path in sorted(glob.glob(os.path.join(raw_dir, "*_page_*.json"))):
    with open(path, "r", encoding="utf-8") as f:
        data = json.load(f)
    for x in data:
        if "pull_request" not in x:
            all_items.append(x)

seen = {}
for it in all_items:
    seen[it["number"]] = it

unique_issues = [seen[k] for k in sorted(seen.keys())]

rows = []
for it in unique_issues:
    labels = [l["name"] for l in it.get("labels", [])]
    components = [l.split("Component:", 1)[1] for l in labels if l.startswith("Component:")]
    ips = [l.split("IP:", 1)[1] for l in labels if l.startswith("IP:")]
    priorities = [l.split("Priority:", 1)[1] for l in labels if l.startswith("Priority:")]
    types = [l.split("Type:", 1)[1] for l in labels if l.startswith("Type:")]
    milestones = it["milestone"]["title"] if it.get("milestone") else ""
    body = it.get("body") or ""
    title = it.get("title") or ""
    assignees = it.get("assignees") or []
    rows.append({
        "issue_number": it["number"],
        "state": it["state"],
        "state_reason": it.get("state_reason") or "",
        "created_at": it["created_at"],
        "updated_at": it["updated_at"],
        "closed_at": it.get("closed_at") or "",
        "comments_count": it.get("comments", 0),
        "assignee_count": len(assignees),
        "has_milestone": int(bool(milestones)),
        "milestone": milestones,
        "labels_count": len(labels),
        "all_labels": "|".join(labels),
        "primary_component": components[0] if components else "Unlabeled",
        "all_components": "|".join(components),
        "primary_ip": ips[0] if ips else "None/System",
        "all_ips": "|".join(ips),
        "priority": priorities[0] if priorities else "Unlabeled",
        "issue_types": "|".join(types),
        "is_dv": int("DV" in components),
        "is_rtl": int("RTL" in components),
        "is_sw": int("Software" in components or "SW" in components),
        "is_tooling": int("Tooling" in components),
        "is_fpga": int("FPGA" in components),
        "is_doc": int("Doc" in components),
        "title": title.replace("\n", " ").replace("\r", " ").strip(),
        "title_len": len(title),
        "body_len": len(body),
        "body_has_code_block": int("```" in body),
        "body_has_link": int("http" in body.lower()),
        "html_url": it["html_url"],
    })

df = pd.DataFrame(rows)
csv_path = os.path.join(base_dir, "data", "opentitan_verification_issues.csv")
df.to_csv(csv_path, index=False, encoding="utf-8")

# Radiografia summary
df["created_dt"] = pd.to_datetime(df["created_at"], utc=True)
df["closed_dt"] = pd.to_datetime(df["closed_at"], utc=True, errors="coerce")
df["res_days"] = (df["closed_dt"] - df["created_dt"]).dt.total_seconds() / 86400.0
closed = df[df["state"] == "closed"].copy()

print(f"\n=== RADIOGRAFIA ===")
print(f"Total unique real Type:Bug issues: {len(df)}")
print(f"State counts: {df['state'].value_counts().to_dict()}")
print(f"State reason counts: {df['state_reason'].value_counts().to_dict()}")
print(f"Date range: {df['created_dt'].min()} to {df['created_dt'].max()}")
print(f"Years distribution: {df['created_dt'].dt.year.value_counts().sort_index().to_dict()}")
print(f"Closed issues with valid res_days: {closed['res_days'].notna().sum()}, negative={int((closed['res_days'] < 0).sum())}")
print(f"Overall resolution days: median={closed['res_days'].median():.2f}, P75={closed['res_days'].quantile(0.75):.2f}, P90={closed['res_days'].quantile(0.90):.2f}, mean={closed['res_days'].mean():.2f}")
print(f"Slow (>30 days) rate among closed: {(closed['res_days'] > 30).mean()*100:.2f}% ({int((closed['res_days'] > 30).sum())}/{len(closed)})")
print(f"Primary component top 12: {df['primary_component'].value_counts().head(12).to_dict()}")
print(f"Primary IP top 15: {df['primary_ip'].value_counts().head(15).to_dict()}")
print(f"Priority counts: {df['priority'].value_counts().to_dict()}")
print(f"Flag counts: DV={df['is_dv'].sum()}, RTL={df['is_rtl'].sum()}, SW={df['is_sw'].sum()}, Tooling={df['is_tooling'].sum()}, FPGA={df['is_fpga'].sum()}")
