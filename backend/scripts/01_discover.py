# scripts/01_discover.py

"""Explore CountRite: log in, then list the user's locations and zones.

Throwaway discovery script. Prints id / name / parent for each location and
zone so I can identify the office and its id, and saves the raw JSON responses
to scripts/output/discover.json.

Run:  python scripts/01_discover.py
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


def get(path, token, params=None):
    """GET an authenticated endpoint and return the parsed JSON."""
    resp = requests.get(
        f"{BASE_URL}{path}",
        headers={"Authorization": f"Bearer {token}"},
        params=params,
    )
    if not resp.ok:
        die(f"GET {path} failed", resp)
    return resp.json()


def print_entities(title, entities):
    """Show id / name / parent for each entity so I can pick the right id."""
    print(f"\n=== {title} ({len(entities)}) ===")
    for e in entities:
        # locations carry parent_id; zones also carry location_id as their context
        parent = e.get("parent_id") or e.get("location_id")
        print(f"  id={e.get('id')}  name={e.get('name')!r}  parent={parent}")


def main():
    OUTPUT.mkdir(exist_ok=True)
    token = login()

    locations = get("/user/location", token)
    zones = get("/user/zone", token)

    print_entities("Locations", locations.get("data", []))
    print_entities("Zones", zones.get("data", []))

    out_file = OUTPUT / "discover.json"
    out_file.write_text(json.dumps({"locations": locations, "zones": zones}, indent=2))
    print(f"\nRaw JSON saved to {out_file}")


if __name__ == "__main__":
    main()
