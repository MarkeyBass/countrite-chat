"""Pure analytics over a list[CountBucket].

Each function takes parsed buckets and returns a plain, JSON-serializable dict.
No network, no side effects. The emphasis (per DATA_MODEL.md) is data quality:
surfacing when the numbers can't be trusted, framed neutrally rather than as a
verdict on sensor health.

Run directly to see all three against the saved real response:
    python backend/src/analytics.py
"""

from __future__ import annotations

import json
import statistics
from collections import defaultdict
from datetime import datetime

try:  # works both as a package (src.analytics) and when run directly
    from .models import CountBucket, parse_report, FIXTURE
except ImportError:
    from models import CountBucket, parse_report, FIXTURE

# Weekday indexing: Sunday=0 .. Saturday=6 via isoweekday() % 7. One scheme everywhere.
WEEKDAYS = ["Sunday", "Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday"]

# Israeli weekend: Friday and Saturday.
WEEKEND_DAYS = {"Friday", "Saturday"}

# Per-weekday breakdowns only make sense for daily buckets.
DAILY = "day"

# A day whose count_in falls this far below its weekday mean looks like a dropout.
DROPOUT_FRACTION = 0.5


def weekday_name(dt: datetime) -> str:
    """Weekday name under the single project-wide scheme (Sunday=0 .. Saturday=6)."""
    return WEEKDAYS[dt.isoweekday() % 7]


def is_weekend(dt: datetime) -> bool:
    """Israeli weekend: Friday or Saturday."""
    return weekday_name(dt) in WEEKEND_DAYS


def _by_weekday(buckets: list[CountBucket]) -> dict[str, list[CountBucket]]:
    """Group buckets by weekday name, preserving Sun-Sat order for present days."""
    groups: dict[str, list[CountBucket]] = defaultdict(list)
    for b in buckets:
        groups[weekday_name(b.dt)].append(b)
    return {day: groups[day] for day in WEEKDAYS if day in groups}


def _stdev(values: list[float]) -> float:
    """Sample stdev, or 0.0 when there aren't enough points to define one."""
    return statistics.stdev(values) if len(values) > 1 else 0.0


def reconciliation(buckets: list[CountBucket], granularity: str = DAILY) -> dict:
    """In/out totals and exit-capture rate (count_out / count_in), plus a per-weekday view.

    Exit-capture rate is a *data-quality* metric — how many entries have a
    matching exit — not a judgement on whether a sensor is faulty. The
    per-weekday breakdown is only meaningful for daily buckets, so it is
    computed only when granularity == "day".
    """
    total_in = sum(b.count_in for b in buckets)
    total_out = sum(b.count_out for b in buckets)

    result = {
        "total_count_in": total_in,
        "total_count_out": total_out,
        "exit_capture_rate": round(total_out / total_in, 4) if total_in else None,
        "note": (
            "exit_capture_rate = count_out / count_in. A data-quality signal "
            "(how many entries have a matching exit), not a verdict on sensor health."
        ),
    }

    if granularity != DAILY:
        result["per_weekday"] = None
        result["per_weekday_note"] = f"per_weekday is only computed for daily granularity (got {granularity!r})."
        return result

    per_weekday = {}
    for day, day_buckets in _by_weekday(buckets).items():
        rates = [b.count_out / b.count_in for b in day_buckets if b.count_in]
        per_weekday[day] = {
            "n": len(day_buckets),
            "is_weekend": day in WEEKEND_DAYS,
            "count_in_mean": round(statistics.mean(b.count_in for b in day_buckets), 1),
            "count_out_mean": round(statistics.mean(b.count_out for b in day_buckets), 1),
            "exit_capture_rate_mean": round(statistics.mean(rates), 4) if rates else None,
            "exit_capture_rate_stdev": round(_stdev(rates), 4) if rates else None,
        }
    result["per_weekday"] = per_weekday
    return result


def data_gaps(buckets: list[CountBucket]) -> dict:
    """Flag suspected dropouts and implausible values.

    A day is flagged when its count_in is more than DROPOUT_FRACTION below that
    weekday's mean (suspected sensor dropout/outage), or when inside is negative
    (physically impossible). A day can carry both reasons.
    """
    weekday_mean = {
        day: statistics.mean(b.count_in for b in day_buckets)
        for day, day_buckets in _by_weekday(buckets).items()
    }

    flagged = []
    for b in buckets:
        day = weekday_name(b.dt)
        mean = weekday_mean[day]
        reasons = []
        if mean and b.count_in < DROPOUT_FRACTION * mean:
            reasons.append(
                f"count_in {b.count_in} is >{int((1 - DROPOUT_FRACTION) * 100)}% "
                f"below {day} mean ({mean:.0f}) — suspected sensor dropout/outage"
            )
        if b.inside_is_implausible:
            reasons.append(f"inside {b.inside} is negative — physically impossible")
        if reasons:
            flagged.append({
                "date": b.dt.date().isoformat(),
                "weekday": day,
                "is_weekend": is_weekend(b.dt),
                "count_in": b.count_in,
                "count_out": b.count_out,
                "inside": b.inside,
                "reasons": reasons,
            })

    return {
        "dropout_fraction": DROPOUT_FRACTION,
        "flagged_count": len(flagged),
        "flagged": flagged,
    }


def weekly_pattern(buckets: list[CountBucket], granularity: str = DAILY) -> dict:
    """Average count_in per weekday (Sun-Sat), plus busiest and quietest weekday.

    Only meaningful for daily buckets — returns nulls with a note otherwise.
    """
    if granularity != DAILY:
        return {
            "avg_count_in_by_weekday": None,
            "busiest_weekday": None,
            "quietest_weekday": None,
            "note": f"weekly_pattern is only computed for daily granularity (got {granularity!r}).",
        }

    averages = {
        day: round(statistics.mean(b.count_in for b in day_buckets), 1)
        for day, day_buckets in _by_weekday(buckets).items()
    }

    busiest = max(averages, key=averages.get) if averages else None
    quietest = min(averages, key=averages.get) if averages else None

    return {
        "avg_count_in_by_weekday": averages,
        "busiest_weekday": busiest,
        "quietest_weekday": quietest,
    }


if __name__ == "__main__":
    raw = json.loads(FIXTURE.read_text())
    buckets = parse_report(raw)
    print(f"Loaded {len(buckets)} buckets from {FIXTURE.name}\n")

    for name, fn in (("reconciliation", reconciliation), ("data_gaps", data_gaps), ("weekly_pattern", weekly_pattern)):
        print(f"=== {name} ===")
        print(json.dumps(fn(buckets), indent=2))
        print()
