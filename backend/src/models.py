"""Validated data layer for CountRite /report responses.

Pure and testable — no network calls. Turns the raw, quirky /report JSON into a
clean list of CountBucket objects. Every quirk documented in DATA_MODEL.md is
handled here rather than assumed away:

- the nested data -> "<dynamic period key>" -> "<entity id>" -> {data, dates} shape
- dates being [] when empty but a dict keyed by a timestamp label when populated
- count fields arriving as strings ("4934") or ints (0)
- inside == count_in - count_out (naive arithmetic; may be negative)

Run directly to prove it round-trips the saved real response:
    python backend/src/models.py
"""

from __future__ import annotations

import json
import logging
from datetime import datetime
from pathlib import Path

from pydantic import BaseModel, ConfigDict, ValidationError, computed_field, field_validator, model_validator

logger = logging.getLogger(__name__)

# dt looks like "2026-04-03 08:00:00"; on daily buckets the time part is a label artifact.
DT_FORMAT = "%Y-%m-%d %H:%M:%S"

FIXTURE = Path(__file__).resolve().parent.parent / "scripts" / "output" / "report_populated.json"


class CountBucket(BaseModel):
    """One time bucket of foot-traffic counts."""

    model_config = ConfigDict(extra="ignore")

    count_in: int
    count_out: int
    inside: int
    dt: datetime

    @field_validator("count_in", "count_out", "inside", mode="before")
    @classmethod
    def _coerce_int(cls, value):
        """Counts come as strings ("4934") or ints (0). Normalise to int."""
        if isinstance(value, str):
            value = value.strip()
        return int(value)

    @field_validator("dt", mode="before")
    @classmethod
    def _parse_dt(cls, value):
        if isinstance(value, datetime):
            return value
        return datetime.strptime(str(value).strip(), DT_FORMAT)

    @model_validator(mode="after")
    def _annotate_arithmetic(self):
        # inside should equal count_in - count_out. Never raise — real data must
        # always parse; just log when a bucket breaks the identity.
        if not self.arithmetic_consistent:
            logger.warning(
                "inside != count_in - count_out at %s: %s != %s - %s",
                self.dt, self.inside, self.count_in, self.count_out,
            )
        return self

    @computed_field
    @property
    def inside_is_implausible(self) -> bool:
        """True when occupancy is negative — physically impossible, a data-quality flag."""
        return self.inside < 0

    @computed_field
    @property
    def arithmetic_consistent(self) -> bool:
        """Whether inside == count_in - count_out for this bucket."""
        return self.inside == self.count_in - self.count_out


def parse_report(raw: dict) -> list[CountBucket]:
    """Drill a raw /report response down to a chronologically sorted bucket list.

    Defensive at every level: a missing or unexpected node yields an empty list
    rather than raising. Individual malformed buckets are skipped (and logged).
    """
    data = (raw or {}).get("data")
    if not isinstance(data, dict) or not data:
        return []

    # The period key is dynamic (e.g. "date_2026-04-03") — take the single node.
    period_node = next(iter(data.values()), None)
    if not isinstance(period_node, dict) or not period_node:
        return []

    # Likewise the entity id ("57") — take the single node.
    entity_node = next(iter(period_node.values()), None)
    if not isinstance(entity_node, dict):
        return []

    dates = entity_node.get("dates")
    if not dates:
        return []

    # dates: [] when empty, or a dict keyed by label -> {"data": {...}} when populated.
    items = dates.values() if isinstance(dates, dict) else dates

    buckets: list[CountBucket] = []
    for item in items:
        fields = item.get("data", item) if isinstance(item, dict) else None
        if not isinstance(fields, dict):
            continue
        try:
            buckets.append(CountBucket(**fields))
        except (ValidationError, ValueError, TypeError) as exc:
            logger.warning("Skipping unparseable bucket %r: %s", fields, exc)

    buckets.sort(key=lambda b: b.dt)
    return buckets


def _show(bucket: CountBucket) -> str:
    return json.dumps(bucket.model_dump(mode="json"))


if __name__ == "__main__":
    raw = json.loads(FIXTURE.read_text())
    buckets = parse_report(raw)

    print(f"Parsed {len(buckets)} buckets from {FIXTURE.name}")

    print("\nFirst 3:")
    for b in buckets[:3]:
        print(" ", _show(b))

    print("\nLast 3:")
    for b in buckets[-3:]:
        print(" ", _show(b))

    implausible = sum(b.inside_is_implausible for b in buckets)
    inconsistent = sum(not b.arithmetic_consistent for b in buckets)
    print(f"\ninside_is_implausible: {implausible} / {len(buckets)}")
    print(f"arithmetic inconsistent: {inconsistent} / {len(buckets)}")
