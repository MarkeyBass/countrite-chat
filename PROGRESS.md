# Progress

_Living status doc — updated on every new fix or feature._

Last updated: 2026-07-05

## Done
- **Data exploration** — throwaway scripts in `backend/scripts/` (01–04) that mapped the CountRite API by hand; findings written up in [DATA_MODEL.md](DATA_MODEL.md).
- **Validated data layer** — `backend/src/models.py` (`CountBucket` + `parse_report`): handles the nested/dynamic-key response, dict-vs-list `dates`, string/int count coercion, negative `inside` as a data-quality flag.
- **Analytics core** — `backend/src/analytics.py`: `reconciliation`, `data_gaps`, `weekly_pattern`. Pure functions, JSON-serializable, data-quality framing. Unified Sunday-first weekday scheme; granularity guards (per-weekday/weekly are daily-only).
- **API layer** — `backend/src/countrite_client.py` (fetch-only client) and `backend/src/main.py`: `GET /brief`, `GET /health`, plus the retained `POST /api/chat` (streaming + tools) for the upcoming LLM work. CORS for localhost + docker. Verified end-to-end against live data.

## Next
- **Frontend** — wire the Next.js app to `GET /brief` and render the brief (traffic, weekly pattern, data-quality flags).
- **LLM narration** — use `POST /api/chat` + tools to turn the `/brief` payload into a plain-language manager brief.

## Key decisions
- **Single `/brief` endpoint** — one composed payload (reconciliation + data_gaps + weekly_pattern + meta) rather than many granular endpoints.
- **Endpoints before tools** — build and verify the deterministic data/API layer first; add LLM narration on top afterward.
- **Israeli weekend** — Friday & Saturday treated as the weekend (`is_weekend` in analytics output).
- **Location 57, `period="date"`, daily** — the only entity with continuous data; `last_x_days` is dead on this account (see DATA_MODEL.md).
- **Data-quality as a first-class feature** — surface when the numbers can't be trusted, framed neutrally rather than as a verdict.
