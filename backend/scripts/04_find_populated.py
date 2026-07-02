# scripts/04_find_populated.py

"""Explore CountRite: find the richest populated historical window and save it.

last_x_days is empty on this account, but fixed periods are populated. This
script probes several period types across a few entities, prints a one-line
summary for each, then saves the combination with the MOST buckets to
scripts/output/report_populated.json.

Run:  python scripts/04_find_populated.py
"""

import json
import os
import sys
import time
from datetime import date, timedelta
from pathlib import Path

import requests
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent
load_dotenv(ROOT / ".env")

BASE_URL = "https://login.countrite.com/api/v3"
OUTPUT = Path(__file__).parent / "output"

DATA_OUTPUT = ["count_in", "count_out", "inside"]
SLEEP_SECONDS = 0.5  # be polite to the rate limit

TODAY = date.today()


def ymd(d):
    return d.strftime("%Y-%m-%d")


# Period configurations to probe. "date" needs an explicit from/to window.
PERIOD_SPECS = [
    {"label": "date last-30d/day", "period": "date", "period_step": "day",
     "form_date_from": ymd(TODAY - timedelta(days=30)), "form_date_to": ymd(TODAY)},
    {"label": "date last-90d/day", "period": "date", "period_step": "day",
     "form_date_from": ymd(TODAY - timedelta(days=90)), "form_date_to": ymd(TODAY)},
    {"label": "last_month/day", "period": "last_month", "period_step": "day"},
    {"label": "this_month/day", "period": "this_month", "period_step": "day"},
    {"label": "this_week/hour", "period": "this_week", "period_step": "hour"},
]

# (source, id, human-readable name)
ENTITIES = [
    ("locations", 57, "CountRite Demo"),
    ("zones", 295, "CR3DS-entrance"),
    ("zones", 763, "EOffice-Test"),
]


def die(message, response=None):
    """Print an error (with HTTP status/body if we have one) and exit."""
    print(f"ERROR: {message}", file=sys.stderr)
    if response is not None:
        print(f"HTTP {response.status_code}: {response.text}", file=sys.stderr)
    sys.exit(1)


def login():
    """Authenticate with COUNTRITE_API_KEY and return a bearer token."""
    api_key = os.getenv("COUNTRITE_API_KEY")
    if not api_key:
        die("COUNTRITE_API_KEY is not set in .env")

    resp = requests.post(f"{BASE_URL}/auth/login", json={"api_key": api_key})
    if not resp.ok:
        die("Login failed", resp)

    token = resp.json().get("access_token")
    if not token:
        die("Login response contained no access_token", resp)

    print("Login OK — access token received (value hidden).")
    return token


def build_body(source, data_id, spec):
    """Build a /report body from an entity and a period spec."""
    body = {
        "source": source,
        "data": data_id,
        "period": spec["period"],
        "period_step": spec["period_step"],
        "data_output": DATA_OUTPUT,
    }
    for key in ("form_date_from", "form_date_to"):
        if key in spec:
            body[key] = spec[key]
    return body


def fetch_report(token, body):
    """POST /report with a full, caller-supplied body and return the parsed JSON."""
    resp = requests.post(
        f"{BASE_URL}/report",
        headers={"Authorization": f"Bearer {token}"},
        json=body,
    )
    if not resp.ok:
        die(f"POST /report failed for {body.get('source')}/{body.get('data')} ({body.get('period')})", resp)
    return resp.json()


def extract_buckets(report, data_id):
    """Drill data -> <period> -> "<id>" -> dates, returned as a flat list.

    The top-level key under `data` is the period name, so we take the single
    node there rather than hard-coding it. `dates` is [] when empty, or a dict
    keyed by a timestamp label -> {"data": {...}} when populated. Normalise both
    shapes to a plain list of bucket dicts so callers don't have to care.
    """
    period_node = next(iter(report.get("data", {}).values()), {})
    dates = period_node.get(str(data_id), {}).get("dates")
    if not dates:
        return []
    items = dates.values() if isinstance(dates, dict) else dates
    return [item.get("data", item) if isinstance(item, dict) else item for item in items]


def sum_count_in(buckets):
    """Sum count_in across buckets (values may be strings, or missing)."""
    return sum(int(b.get("count_in") or 0) for b in buckets)


def date_range(buckets):
    """Min/max of the per-bucket `dt` field (ISO-ish strings sort correctly)."""
    dts = [b.get("dt") for b in buckets if b.get("dt")]
    return (min(dts), max(dts)) if dts else ("-", "-")


def main():
    OUTPUT.mkdir(exist_ok=True)
    token = login()

    results = []  # (n_buckets, label, source, data_id, name, spec, report)

    print("\n=== Probing period types across entities ===")
    for source, data_id, name in ENTITIES:
        for spec in PERIOD_SPECS:
            body = build_body(source, data_id, spec)
            report = fetch_report(token, body)
            buckets = extract_buckets(report, data_id)
            lo, hi = date_range(buckets)
            label = f"{source}/{data_id} {name} | {spec['label']}"
            print(f"  {label} -> {len(buckets)} buckets, total count_in={sum_count_in(buckets)}, range {lo}..{hi}")
            results.append((len(buckets), label, source, data_id, name, spec, report))
            time.sleep(SLEEP_SECONDS)

    n_buckets, label, source, data_id, name, spec, report = max(results, key=lambda r: r[0])
    if n_buckets == 0:
        print("\nNo combination returned populated data.")
        return

    buckets = extract_buckets(report, data_id)
    print(f"\n=== Richest: {label} ({n_buckets} buckets) ===")
    print("first 5:")
    print(json.dumps(buckets[:5], indent=2))
    print("last 5:")
    print(json.dumps(buckets[-5:], indent=2))

    out_file = OUTPUT / "report_populated.json"
    out_file.write_text(json.dumps(report, indent=2))
    print(f"\nFull response saved to {out_file}")
    print(f"WINNER: {source}/{data_id} {name} — period '{spec['period']}' step '{spec['period_step']}' ({n_buckets} buckets)")


if __name__ == "__main__":
    main()
