# CountRite — Foot-traffic Brief

> A Proof of Concept that turns raw CountRite people-counting data into a plain-language business brief — not another dashboard of graphs.

Instead of charts, a manager opens the app and, within seconds, sees a proactive
**foot-traffic brief**: entry/exit totals, exit-capture rate, the busiest/quietest
weekday, and — most importantly — **flagged data-quality issues** (suspected sensor
dropouts and physically-impossible occupancy). They can then ask follow-up questions
in natural language.

The stack is a **Next.js** chat UI talking to a **FastAPI** backend that fetches from
the CountRite API, validates the (quirky) response, computes insights, and streams an
LLM answer with tool calling.

> **Scope:** this PoC is limited to the CountRite Demo location (id 57) — the only site with continuous data on this account. See [DATA_MODEL.md](DATA_MODEL.md) for why.

## Project Structure

```
├── backend/                     # FastAPI service (Python 3.12)
│   ├── src/
│   │   ├── main.py              # API entry: /brief, /api/chat, /health
│   │   ├── countrite_client.py  # Thin CountRite API client (login + /report)
│   │   ├── models.py            # Pydantic parsing/validation of /report JSON
│   │   ├── analytics.py         # Pure insight functions over parsed data
│   │   ├── brief.py             # Orchestrates fetch → parse → analyse
│   │   └── utils/               # Streaming, tool definitions, prompts
│   ├── scripts/                 # One-off data-exploration scripts
│   ├── requirements.txt         # Python dependencies (pinned)
│   ├── Dockerfile               # Production image
│   └── .env.example             # Backend environment template
├── frontend/                    # Next.js 14 app (App Router, React 18)
│   ├── app/                     # Routes, layout, OG image
│   ├── components/              # Chat UI, message, traffic-brief card
│   ├── package.json             # Node dependencies
│   ├── Dockerfile               # Production image
│   └── .env.example             # Frontend environment template
├── docker-compose.yml           # Production: frontend + backend
└── DATA_MODEL.md                # Notes on the CountRite /report data shape
```

## Prerequisites

You must have the following **installed** to run this project:

- **Python 3.12+** — for the backend
- **Node.js 18+** and **pnpm** (via Corepack: `corepack enable pnpm`) — for the frontend
- **Docker** and **Docker Compose v2**, with the **Docker daemon running** — for the containerized run (Option 2), and generally required for this project

Credentials needed either way:

- An **OpenAI API key**
- **CountRite API credentials** (sent separately) to fetch real data

## Environment Setup

Create the backend env file from the template and fill in your keys:

```bash
cp backend/.env.example backend/.env
```

| Variable | Description | Required |
|----------|-------------|----------|
| `OPENAI_API_KEY` | OpenAI API key (powers the chat) | Yes |
| `COUNTRITE_API_KEY` | CountRite API key (fetches real data) | Yes |
| `USERNAME` / `PASSWORD` | CountRite login (fallback auth) | No — not currently used (auth is via `COUNTRITE_API_KEY`) |
| `FRONTEND_URL` | Extra CORS origin | No (defaults included) |

The frontend needs no setup locally — `NEXT_PUBLIC_API_URL` defaults to
`http://localhost:8000`. To override it, copy `frontend/.env.example` to
`frontend/.env.local`.

## Running the Project

### Option 1 — Local (two terminals)

**Terminal 1 — backend:**

```bash
cd backend
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
uvicorn src.main:app --reload --port 8000
```

**Terminal 2 — frontend:**

```bash
cd frontend
corepack enable pnpm               # first time only
pnpm install
pnpm dev
```

Open **http://localhost:3000**. The Next.js dev server proxies `/api/*` to the
backend on port 8000. Interactive API documentation (Swagger UI) is available at
**http://localhost:8000/docs**.

### Option 2 — Docker Compose

Docker uses **two `.env` files**, for two different purposes:

- **`backend/.env`** — injected into the backend container at runtime (via
  `env_file`). Holds `COUNTRITE_API_KEY`, the login credentials, etc.
- **root `.env`** — read by Docker Compose itself to interpolate
  `${OPENAI_API_KEY}` in `docker-compose.yml`. Compose automatically loads a
  `.env` next to the compose file, so the key must live here (not just in
  `backend/.env`).

Both files are gitignored.

```bash
# 1. Backend runtime config (COUNTRITE_API_KEY, login, ...)
cp backend/.env.example backend/.env

# 2. OpenAI key for Compose ${OPENAI_API_KEY} interpolation — put it in the root .env
echo "OPENAI_API_KEY=sk-your-api-key" > .env
#    (alternatively, `export OPENAI_API_KEY=sk-your-api-key` before the next step)

# 3. Build and start both services
docker compose up --build
```

Then open **http://localhost:3000** (frontend) — the backend is on
**http://localhost:8000**, with interactive API documentation (Swagger UI) at
**http://localhost:8000/docs**. Stop with `Ctrl+C`, or run `docker compose down`.

## API Endpoints

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/brief` | GET | Foot-traffic brief (`?days=`, `?granularity=day\|week\|month`) |
| `/api/chat` | POST | Streaming chat with tool calling |
| `/health` | GET | Health check |
| `/docs` | GET | FastAPI auto-generated API docs |

## Required Libraries

### Backend (Python — pinned in `backend/requirements.txt`)

| Library | Purpose |
|---------|---------|
| `fastapi` + `starlette` | Web framework / ASGI |
| `uvicorn` | ASGI server |
| `openai` | LLM chat + tool calling |
| `pydantic` | Response validation / data models |
| `requests` | HTTP calls to the CountRite API |
| `python-dotenv` | Load `.env` configuration |

### Frontend (Node — declared in `frontend/package.json`)

| Library | Purpose |
|---------|---------|
| `next` (14) + `react` / `react-dom` (18) | App framework |
| `ai` + `@ai-sdk/react` | Streaming chat UI (Vercel AI SDK) |
| `streamdown` | Streaming Markdown rendering |
| `tailwindcss` (+ `tailwind-merge`, `tailwindcss-animate`) | Styling |
| `framer-motion` | Animations |
| `lucide-react` | Icons |
| `sonner` | Toast notifications |
| `@radix-ui/react-slot`, `class-variance-authority`, `clsx` | UI primitives |
| `zod` | Schema validation |
| `date-fns`, `usehooks-ts`, `geist` | Dates, hooks, font |
| `typescript`, `eslint`, `eslint-config-next` | Tooling (dev) |

## Learn More


- **[DATA_MODEL.md](DATA_MODEL.md)** — the quirks of the CountRite `/report` response and how they're handled.
