# Progress

_Living status doc — updated on every new fix or feature._

Last updated: 2026-07-06

## Done
- **Data exploration** — throwaway scripts in `backend/scripts/` (01–04) that mapped the CountRite API by hand; findings written up in [DATA_MODEL.md](DATA_MODEL.md).
- **Validated data layer** — `backend/src/models.py` (`CountBucket` + `parse_report`): handles the nested/dynamic-key response, dict-vs-list `dates`, string/int count coercion, negative `inside` as a data-quality flag.
- **Analytics core** — `backend/src/analytics.py`: `reconciliation`, `data_gaps`, `weekly_pattern`. Pure functions, JSON-serializable, data-quality framing. Unified Sunday-first weekday scheme; granularity guards (per-weekday/weekly are daily-only).
- **API layer** — `backend/src/countrite_client.py` (fetch-only client) and `backend/src/main.py`: `GET /brief`, `GET /health`, plus `POST /api/chat` (streaming + tools). CORS for localhost + docker. Verified end-to-end against live data.
- **Shared brief builder** — `backend/src/brief.py` (`build_brief`): single fetch→parse→analyse source of truth; `/brief` now delegates to it.
- **LLM narration** — `get_traffic_brief` tool (Pydantic-validated `BriefParams`, default 90-day window) in `backend/src/utils/tools.py`, and a manager-brief `SYSTEM_PROMPT` in `backend/src/utils/prompt.py`.
- **Chat wired end-to-end** — `stream.py` runs the tool loop server-side (tool → feed result back → narrate) in one `/api/chat` response; frontend `TrafficBrief` card renders the tool output and the narration streams below it. Verified in-browser: one request, clean card + summary, no loop.
- **Grounding / anti-fabrication** — `build_brief` returns a per-bucket `series` (date + counts) so the model cites real per-day/week/month numbers; the prompt forbids inventing figures. Chat temperature 0.2. Tool calls log validated args (`countrite.tools`). `backend/scripts/verify_chat.py` prints tool name/args/output for any message. The prompt distinguishes "fetch it (call the tool for any supported window/granularity, proactively)" from "genuinely unavailable (hourly, other sites, per-sensor) → say 'I don't have that'" — so follow-up requests like "monthly for 6 months" fetch instead of refusing. Verified single- and multi-turn. Series footprint is small (~2.4k tokens for 90d daily), not a context concern.
- **Frontend chat UI** — the brief auto-loads on page open (opening prompt hidden) so it appears proactively; Vercel template chrome removed (navbar, overview intro, template metadata → CountRite branding); foot-traffic quick-action suggestions (last 30 days / weekly / monthly / data-quality) shown after the brief; `TrafficBrief` card polished with Israeli `DD/MM/YYYY` dates and amber data-quality chips. Verified in-browser.

## Next
- **⚠️ De-hardcode the location (soon!)** — the app is pinned to location 57 (default *and* only option). See the URGENT item in [FUTURE_PLANS.md](FUTURE_PLANS.md).
- **Deploy / hardening** — chat error & empty-data states, then deployment (frontend Vercel, backend container). (A pre-existing React "max update depth" warning is noted in FUTURE_PLANS.md — harmless, deferred.)
- **Longer-term direction** — see [FUTURE_PLANS.md](FUTURE_PLANS.md): a model layer for larger datasets, more CountRite API calls as separate tools, and complex/chained tool calling as the app grows.

## Key decisions
- **Server-side agentic loop** — the backend owns the tool→narrate loop (in `stream.py`, capped by `max_rounds`) so `/api/chat` returns tool step + answer in one response. Client-side auto-continue (`sendAutomaticallyWhen`) looped with server-executed tools, so we moved the loop to the backend.
- **Single `/brief` endpoint + shared `build_brief`** — one composed payload (reconciliation + data_gaps + weekly_pattern + meta); the endpoint and the chat tool call the same builder so they can't drift.
- **Endpoints before tools** — build and verify the deterministic data/API layer first; add LLM narration on top afterward.
- **Tool defaults to a 90-day window** — wide enough that data-quality alerts surface by default; the LLM narrows it (e.g. days=30) when the user asks.
- **Israeli weekend** — Friday & Saturday treated as the weekend (`is_weekend` in analytics output).
- **Location 57, `period="date"`, daily** — the only entity with continuous data; `last_x_days` is dead on this account (see DATA_MODEL.md).
- **Data-quality as a first-class feature** — surface when the numbers can't be trusted, framed neutrally rather than as a verdict.
