# scripts/02_fetch_report.py
"""Explore CountRite: fetch a raw /report response and probe its shape.

The documented response schema ({"data": string}) is unreliable, so this script
prints and saves the REAL raw JSON, then *attempts* to load it into pandas
without assuming a shape. The pandas step is best-effort: if it fails, the raw
JSON is still printed and saved.

Fill in LOCATION_ID below (from scripts/output/discover.json) then run:
    python scripts/02_fetch_report.py
"""

import json
import os
import sys
from pathlib import Path

import requests
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent
load_dotenv(ROOT / ".env")

BASE_URL = "https://login.countrite.com/api/v3"
OUTPUT = Path(__file__).parent / "output"

# --- Fill these in after running 01_discover.py ---
LOCATION_ID = 0            # a location id (or zone id) from discover.json
SOURCE = "locations"       # "locations" or "zones" — must match the id above

# --- Report window ---
PERIOD = "last_x_days"
PERIOD_X = 7               # the "x" in last_x_days
# NOTE: the OpenAPI spec never names the field that carries the "x", so this is a
# best guess. If the API rejects it (422), try "period_amount", "x", or "amount".
PERIOD_X_FIELD = "period_x"
PERIOD_STEP = "hour"
DATA_OUTPUT = ["count_in", "count_out", "inside"]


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


def fetch_report(token):
    """POST /report and return the parsed JSON."""
    body = {
        "source": SOURCE,
        "data": LOCATION_ID,
        "period": PERIOD,
        PERIOD_X_FIELD: PERIOD_X,
        "period_step": PERIOD_STEP,
        "data_output": DATA_OUTPUT,
    }
    print("POST /report body:")
    print(json.dumps(body, indent=2))

    resp = requests.post(
        f"{BASE_URL}/report",
        headers={"Authorization": f"Bearer {token}"},
        json=body,
    )
    if not resp.ok:
        die("POST /report failed", resp)
    return resp.json()


def inspect_with_pandas(report):
    """Best-effort load into a DataFrame. Never fatal — raw JSON is already saved."""
    try:
        import pandas as pd

        # We don't know the real shape yet. The documented schema says data is a
        # string; if so, parse it. Otherwise use whatever "data" holds.
        data = report.get("data", report)
        if isinstance(data, str):
            data = json.loads(data)
        df = pd.DataFrame(data)

        print("\n=== pandas view ===")
        print("shape:", df.shape)
        print("\ndtypes:")
        print(df.dtypes)
        print("\nhead:")
        print(df.head())

        # Try to find and summarise a timestamp column.
        time_cols = [
            c for c in df.columns
            if any(k in str(c).lower() for k in ("time", "date", "timestamp", "dt"))
        ]
        for c in time_cols:
            ts = pd.to_datetime(df[c], errors="coerce")
            print(f"\n{c}: min={ts.min()}  max={ts.max()}")
        if not time_cols:
            print("\nNo obvious timestamp column — inspect report_raw.json manually.")
    except Exception as exc:
        print(f"\npandas inspection skipped ({type(exc).__name__}: {exc})")
        print("Raw JSON is saved above — inspect report_raw.json to learn the shape.")


def main():
    if LOCATION_ID == 0:
        die("Set LOCATION_ID near the top of this file (run 01_discover.py first).")

    OUTPUT.mkdir(exist_ok=True)
    token = login()

    report = fetch_report(token)

    out_file = OUTPUT / "report_raw.json"
    out_file.write_text(json.dumps(report, indent=2))
    print("\n=== RAW /report RESPONSE ===")
    print(json.dumps(report, indent=2))
    print(f"\nRaw JSON saved to {out_file}")

    inspect_with_pandas(report)


if __name__ == "__main__":
    main()
