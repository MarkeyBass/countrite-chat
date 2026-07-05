"""Shared foot-traffic brief builder: fetch → parse → analyse.

One source of truth used by both GET /brief and the get_traffic_brief chat tool,
so the endpoint and the LLM can never drift apart.
"""

from __future__ import annotations

from datetime import date, timedelta

try:  # works both as a package (src.brief) and when run directly
    from .models import parse_report
    from .analytics import reconciliation, data_gaps, weekly_pattern
    from .countrite_client import CountRiteClient, CountRiteError
except ImportError:
    from models import parse_report
    from analytics import reconciliation, data_gaps, weekly_pattern
    from countrite_client import CountRiteClient, CountRiteError

DEFAULT_LOCATION_ID = 57  # per DATA_MODEL.md, the only entity with continuous data


def build_brief(days: int = 90, granularity: str = "day", location_id: int = DEFAULT_LOCATION_ID) -> dict:
    """Fetch, parse, and analyse a foot-traffic brief for a recent window.

    Returns the composed payload (meta + reconciliation + data_gaps +
    weekly_pattern). On fetch failure or empty data it returns a dict carrying an
    `error` key rather than raising, so callers (endpoint or tool) can decide.
    """
    date_to = date.today()
    date_from = date_to - timedelta(days=days)
    meta = {
        "location_id": location_id,
        "window": {"from": date_from.isoformat(), "to": date_to.isoformat(), "days": days},
        "granularity": granularity,
    }

    client = CountRiteClient()
    try:
        raw = client.fetch_report(
            source="locations",
            data_id=location_id,
            date_from=date_from.isoformat(),
            date_to=date_to.isoformat(),
            period_step=granularity,
        )
    except CountRiteError as exc:
        return {"error": "fetch_failed", "detail": str(exc), "meta": meta}

    buckets = parse_report(raw)
    if not buckets:
        return {"error": "no_data", "detail": "No buckets returned for this window.", "meta": {**meta, "bucket_count": 0}}

    # Per-bucket series so the LLM can cite real per-day/week/month numbers
    # instead of inventing them. `date` is the bucket's start date.
    series = [
        {
            "date": b.dt.date().isoformat(),
            "count_in": b.count_in,
            "count_out": b.count_out,
            "inside": b.inside,
        }
        for b in buckets
    ]

    return {
        "meta": {**meta, "bucket_count": len(buckets)},
        "reconciliation": reconciliation(buckets, granularity),
        "data_gaps": data_gaps(buckets),
        "weekly_pattern": weekly_pattern(buckets, granularity),
        "series": series,
    }
