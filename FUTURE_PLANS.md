# Future Plans

Forward-looking notes for when the app grows beyond the current single-tool,
single-location brief. Not scheduled work — a place to capture direction so the
current design leaves room for it.

## ⚠️⚠️⚠️ URGENT — de-hardcode the location (MUST be fixed soon!!!)

**The app is pinned to a single hardcoded location (id 57).** 57 is fine as the
**default**, but right now it is also the **ONLY** option — the assistant cannot
reach any of the user's other locations. **This must be fixed soon!!!**

- `CountRiteClient` only has `login()` / `fetch_report()` — no way to list locations.
- `/user/location` (returns the user's locations: id / name / parent) exists only in
  the throwaway `backend/scripts/01_discover.py`, **not in the app**.
- `57` is hardcoded across `brief.py`, `tools.py`, `main.py`, and the system prompt.

**Fix (keep 57 as the DEFAULT, not the only option):**
1. Add `CountRiteClient.list_locations()` → `GET /user/location`.
2. Add a `list_locations` tool, and let `get_traffic_brief` take an optional
   `location_id` (default 57), so the assistant can discover and brief any of the
   user's locations.

> ⚠️ Until this lands, the app only works for location 57. Do not ship as-is. ⚠️

## 1. A model layer for larger datasets

Today the brief passes the full per-bucket `series` straight into the chat
context (~2.4k tokens for a 90-day daily window — fine now). This will not scale
as the data grows: more locations, longer windows, and finer granularity would
overflow the context and dilute the model's focus.

**Need:** a model/summarization layer between the raw data and the chat, so the
assistant reasons over *condensed* data instead of raw rows. Options to explore:
- Pre-aggregate/summarize large series server-side before handing them to the LLM.
- Retrieval (RAG) over historical data so only the relevant slice enters context.
- A dedicated model step for heavy numeric reasoning / anomaly detection, feeding
  its conclusions (not the raw rows) into the narration model.

## 2. More API calls exposed as separate tools

The chat currently has one data tool (`get_traffic_brief`). The CountRite API
offers much more (live occupancy, zones, entrances, comparisons, transactions,
height analytics, etc. — see DATA_MODEL.md).

**Need:** add these as *separate, well-scoped tools* over time — e.g. a
`get_live_occupancy` tool (`/report/live-inside`), a `list_locations`/`list_zones`
discovery tool, a `compare_locations` tool. Keep each tool small and validated
(Pydantic params, like `BriefParams`) so the model can pick the right one rather
than one giant do-everything tool.

## 3. Complex and chained tool calling

The current flow is a single tool call → narrate. As capability grows the
assistant will need richer, multi-step flows:
- **Chained calls** — one tool's output feeds the next (e.g. `list_locations` →
  pick one → `get_traffic_brief` for it; or discover a flagged day, then fetch
  that day at hourly granularity).
- **Multiple tools per turn** — combine live occupancy + historical brief to
  answer "how does right now compare to a normal day?".
- **Conditional / iterative reasoning** — the model decides which follow-up calls
  to make based on intermediate results.

The server-side agentic loop in `stream.py` (capped by `max_rounds`) already
supports multiple rounds, so this mostly needs more tools plus prompt guidance on
how to sequence them — and eventually raising/tuning `max_rounds`.

## Known issues (deferred, harmless for now)

- **React "Maximum update depth exceeded" warning on mount.** Pre-existing in the
  original template (fires even with our auto-load disabled). It's a bounded burst
  during hydration that React recovers from — the app renders and works fine, so
  it's deferred. Source is a `setState`-in-effect loop in the input hooks
  (`usehooks-ts` `useLocalStorage` / `useWindowSize`) in `multimodal-input.tsx`;
  removing the unstable dep from the localStorage-sync effect helped but didn't
  fully clear it. Fix later by replacing/guarding those hooks.
