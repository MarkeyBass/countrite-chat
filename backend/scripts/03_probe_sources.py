# scripts/03_probe_sources.py

"""Explore CountRite: probe several sources to see which return real time-series.

For each candidate (source, id) it POSTs /report and reports how many date
buckets came back and the total count_in. Then, for the first candidate that
had a non-empty `dates` array, it re-fetches at hourly resolution and prints
the first few buckets so I can see the exact per-bucket field structure.

Run:  python scripts/03_probe_sources.py
"""

import json
import os
import sys
import time
from pathlib import Path

import requests
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent
load_dotenv(ROOT / ".env")

BASE_URL = "https://login.countrite.com/api/v3"
OUTPUT = Path(__file__).parent / "output"

# (source, id, human-readable name) — from 01_discover.py
CANDIDATES = [
    ("locations", 57, "CountRite Demo root"),
    ("zones", 244, "Irisys 4d"),
    ("zones", 294, "Sigma"),
    ("zones", 359, "Hella"),
    ("zones", 295, "CR3DS"),
    ("zones", 763, "EOffice Test"),
]

DATA_OUTPUT = ["count_in", "count_out", "inside"]
SLEEP_SECONDS = 0.5  # be polite to the rate limit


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


def fetch_report(token, source, data_id, period_x, period_step):
    """POST /report for one source/id and return the parsed JSON."""
    body = {
        "source": source,
        "data": data_id,
        "period": "last_x_days",
        "period_x": period_x,
        "period_step": period_step,
        "data_output": DATA_OUTPUT,
    }
    resp = requests.post(
        f"{BASE_URL}/report",
        headers={"Authorization": f"Bearer {token}"},
        json=body,
    )
    if not resp.ok:
        die(f"POST /report failed for {source}/{data_id}", resp)
    return resp.json()


def extract_buckets(report, data_id):
    """Drill data -> last_x_days -> "<id>" -> dates, returned as a flat list.

    `dates` comes back as [] when empty, but when populated it's a dict keyed by
    a timestamp label -> {"data": {...fields...}}. Normalise both shapes to a
    plain list of bucket dicts so callers don't have to care.
    """
    node = report.get("data", {}).get("last_x_days", {}).get(str(data_id), {})
    dates = node.get("dates")
    if not dates:
        return []
    items = dates.values() if isinstance(dates, dict) else dates
    return [item.get("data", item) if isinstance(item, dict) else item for item in items]


def sum_count_in(buckets):
    """Sum count_in across buckets (values may be strings, or missing)."""
    return sum(int(b.get("count_in") or 0) for b in buckets)


def main():
    OUTPUT.mkdir(exist_ok=True)
    token = login()

    first_populated = None  # (source, id, name)

    print("\n=== Probing candidates (period=last_x_days, x=30, step=day) ===")
    for source, data_id, name in CANDIDATES:
        report = fetch_report(token, source, data_id, period_x=30, period_step="day")
        buckets = extract_buckets(report, data_id)
        print(f"  {source}/{data_id} {name} -> {len(buckets)} buckets, total count_in={sum_count_in(buckets)}")
        if buckets and first_populated is None:
            first_populated = (source, data_id, name)
        time.sleep(SLEEP_SECONDS)

    if first_populated is None:
        print("\nNo candidate returned a non-empty dates array.")
        return

    source, data_id, name = first_populated
    print(f"\n=== First populated: {source}/{data_id} {name} — re-fetching hourly (x=7) ===")
    report = fetch_report(token, source, data_id, period_x=7, period_step="hour")
    buckets = extract_buckets(report, data_id)

    print(f"{len(buckets)} buckets; first 5:")
    print(json.dumps(buckets[:5], indent=2))

    out_file = OUTPUT / "report_populated.json"
    out_file.write_text(json.dumps(report, indent=2))
    print(f"\nFull response saved to {out_file}")


if __name__ == "__main__":
    main()
