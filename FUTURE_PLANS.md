# Future Plans

Forward-looking notes for when the app grows beyond the current single-tool,
single-location brief. Not scheduled work — a place to capture direction so the
current design leaves room for it.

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
