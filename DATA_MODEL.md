# CountRite Data Model & Findings

> Working notes from hands-on exploration of the CountRite API (Postman + throwaway scripts).
> Purpose: document how the data actually behaves — verified by direct requests, not assumptions —
> so the build rests on facts I can defend.

---

## 1. The entity hierarchy

```
Company (28)
└─ Location            ← a physical site; query target for /report
   └─ Zone             ← a sub-area wired to specific physical sensors
      └─ Sensor        ← the hardware doing the counting
```

**Locations available on this account (`GET /user/location`):**

| id  | name           | parent_id | note                                    |
|-----|----------------|-----------|-----------------------------------------|
| 57  | CountRite Demo | null      | root/aggregate site — **all real data** |
| 232 | Demo Shop1     | 57        | empty child shop — no counts            |

**Zones (`GET /user/zone`)** belong to a location via `location_id`. On location 57 they are named
after **sensor models / test rigs** ("Irisys 4d", "Sigma", "MS_AI_125_4G", "EOffice Test"), which
strongly indicates **location 57 is a demo/lab site** where different sensors are mounted and tested —
not a real store layout.

**Conclusion:** Location **57** is the only entity with meaningful, continuous data. Individual zones
are sparse, intermittent test fixtures. **All analysis targets `source=locations, data=57`.**

---

## 2. The endpoints that matter

| Endpoint                 | Method | Purpose                                              |
|--------------------------|--------|------------------------------------------------------|
| `/auth/login`            | POST   | `{"api_key": "..."}` → returns `access_token` (JWT)  |
| `/user/location`         | GET    | Discover location ids the token can see              |
| `/user/zone`             | GET    | Discover zone ids + their sensors                    |
| `/report`                | POST   | **Historical time series** — the core data source    |
| `/report/live-inside`    | POST   | Live occupancy snapshot right now                    |

Base URL: `https://login.countrite.com/api/v3` · Auth header: `Authorization: Bearer <token>`.

---

## 3. How `/report` works (verified by changing one field at a time)

Request body:

```json
{
  "source": "locations",
  "data": 57,
  "period": "date",
  "form_date_from": "2026-04-03",
  "form_date_to": "2026-07-02",
  "period_step": "day",
  "data_output": ["count_in", "count_out", "inside"]
}
```

Two independent knobs:

- **`form_date_from` / `form_date_to`** set the **window** (used when `period="date"`).
- **`period_step`** sets the **granularity** the data is aggregated into. Verified: the same 90-day window returns

  | period_step | buckets | example key      |
  |-------------|---------|------------------|
  | `day`       | 91      | `"Fri. Apr 3, 2026"` |
  | `week`      | 13      | `"2026 - 14"` (ISO week) |
  | `month`     | 4       | `"2026 - Apr"`   |

  Cross-checked: April's daily `count_in` sum ≈ the April `month` bucket (~112,720). The API is
  genuinely aggregating the same underlying data into coarser buckets.

- **`last_x_days` period is dead on this account** — always returns empty `dates`. Use `period="date"`
  with explicit from/to for reliable history.

---

## 4. Response shape (the part that bites you)

The documented schema (`{"data": string}`) is **wrong**. Real shape:

```
data
└─ "<period_key>"          ← dynamic, e.g. "date_2026-04-03" — grab the single node, don't hardcode
   └─ "<entity_id>"        ← e.g. "57"
      ├─ data:  { ...location metadata... }
      └─ dates: <time series>   ← the payload
```

**`dates` has two shapes:**
- **Empty:** `[]` (a list)
- **Populated:** a **dict keyed by a timestamp label**, each value wrapped in `{"data": {...}}`:

```json
"Fri. Apr 3, 2026": { "data": { "count_in": "4934", "dt": "2026-04-03 08:00:00", "count_out": "3575", "inside": "1359" } }
```

Any parser must handle both.

---

## 5. Field-level facts (verified quirks — must be handled in code)

- **Counts are inconsistently typed:** usually strings (`"4934"`) but sometimes ints (`0`).
  → coerce both to int.
- **`inside` = `count_in` − `count_out`, exactly** (0 exceptions across 91 daily buckets).
  It is *naive arithmetic*, not a validated occupancy measurement.
- **`inside` can be negative** (zone 763, June = **−41**) when `count_out` > `count_in`.
  Physically impossible → a data-quality signal, not a real occupancy.
- **`dt`** is the bucket timestamp; on daily/coarser buckets the `08:00:00` time portion is a label
  artifact — use the date part only.
- **Timezone is `Asia/Jerusalem`** — relevant for any hour-of-day work.
- **Daily `inside` reset ~05:00** (`reset_insides.reset_at`) — the "inside" counter zeroes each morning.

---

## 6. Data-quality realities on this account (observed, not assumed)

- **Location 57:** clean, continuous daily series for the full 90 days. The usable dataset.
- **Zones:** unreliable — sparse counts, sensors dropping offline (zone 763's sensor `lastdata_at`
  = **2026-06-19**, so July returns all zeros), `inside` going negative, mixed types.
- **Live vs. historical don't reconcile cleanly:** `/report/live-inside` shows location 57 `inside=733`
  while every zone shows `0` — live occupancy is tracked at location level, not summed from zones.
- **In/out imbalance at location 57:** over 90 days, total `count_in`≈359k vs `count_out`≈263k
  (~27% of entries have no matching exit). This is **noted as a data-quality question to investigate**,
  *not* asserted as a definitive sensor fault — location 57 aggregates heterogeneous test sensors, so
  the imbalance could be coverage/calibration rather than a single broken device.

---

## 7. Conclusion — what this dataset can and can't support

**Can support (defensible):**
- Daily traffic analysis at **location 57** over a chosen window.
- Clear weekly rhythm (weekdays busy, Saturday ~1/6 of a weekday, Sunday busiest).
- **Data-quality / integrity detection** as a first-class insight: sensor-dropout days, implausible
  values (negative `inside`), and in/out imbalance — i.e. telling a manager *when the numbers can't
  be trusted*, which is invisible on a standard dashboard.

**Can't support (would be building on sand):**
- Zone-to-zone comparison (zones are dormant/intermittent test rigs).
- Treating `inside` as a trustworthy live occupancy without cleaning.
- Sub-daily detail at zone level (hourly is location-only here).

**Chosen foundation for the build:** `source=locations, data=57`, `period="date"`, daily granularity,
with data-quality handling built in rather than assumed away.

---

*All facts above were confirmed by direct Postman requests; the collection is saved and can be
re-run live to demonstrate any point.*
