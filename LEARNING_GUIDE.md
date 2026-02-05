# Microservice Chatbot Template - Learning Guide

This guide walks you through the codebase in the order you should read it to understand how everything connects.

---

## Project Overview

A production-ready chatbot template with:
- **Frontend:** Next.js (React) - displays chat UI
- **Backend:** FastAPI (Python) - handles AI logic via OpenAI
- **Docker:** Containerized deployment for both services
- **Streaming:** Real-time AI responses
- **Tools:** AI can call functions (e.g., get weather)

---

## Step 1: Start at the Root (Big Picture)

### 1.1 `README.md`
- **What it tells you:** Project overview, folder structure, how to run locally, environment variables needed
- **Read this to understand:** The "what" and "how" of the entire project

### 1.2 `.gitignore`
- **What it tells you:** What files are NOT in version control (secrets, build artifacts, dependencies)
- **Key insight:** If you see a folder mentioned here but missing from the repo, it's generated or contains secrets

### 1.3 `docker-compose.yml` (skim for now)
- **What it tells you:** How the two services (frontend, backend) connect in production
- **Key insight:** Notice `frontend` depends on `backend`, and they communicate via a shared network

---

## Step 2: Backend First (The Brain)

The backend handles all the AI logic. Start here because it's the core functionality.

### 2.1 `backend/src/main.py` - START HERE

This is the entry point - FastAPI app definition.

| Lines | What it does |
|-------|--------------|
| 1-13 | **Imports** - FastAPI, OpenAI client, and local utils |
| 16 | **`load_dotenv()`** - Loads `.env` file into environment |
| 18 | **`app = FastAPI()`** - Creates the web server |
| 21-37 | **CORS setup** - Allows frontend (localhost:3000) to call this API |
| 40-41 | **`ChatRequest`** - Defines expected request shape using Pydantic |
| 44-47 | **`/health`** - Simple endpoint to check if server is running |
| 50-65 | **`/api/chat`** - THE MAIN ENDPOINT - receives messages, calls OpenAI, streams back |

**Key flow in `/api/chat`:**
1. Extract messages from request
2. Convert to OpenAI format (`convert_to_openai_messages`)
3. Create OpenAI client with API key
4. Return streaming response (`stream_text`)

### 2.2 `backend/src/utils/prompt.py`
- **Purpose:** Converts frontend message format to OpenAI's expected format
- **Key class:** `ClientMessage` - the shape of data coming from frontend
- **Key function:** `convert_to_openai_messages()` - the translator
- Handles text, images, file attachments, and tool calls

### 2.3 `backend/src/utils/stream.py`
- **Purpose:** Handles streaming responses (Server-Sent Events)
- **Key function:** `stream_text()` - yields chunks of AI response as they arrive
- **Why streaming:** So users see text appear word-by-word, not wait for full response

### 2.4 `backend/src/utils/tools.py`
- **Purpose:** Defines "tools" the AI can use (like getting weather)
- **Key concept:** AI can call functions, not just generate text
- **`get_current_weather()`** - Example tool that fetches real weather data
- **`TOOL_DEFINITIONS`** - Tells OpenAI what tools exist and their parameters
- **`AVAILABLE_TOOLS`** - Maps tool names to actual Python functions

**To add a new tool:**
1. Write the function
2. Add its definition to `TOOL_DEFINITIONS`
3. Add mapping to `AVAILABLE_TOOLS`

### 2.5 `backend/requirements.txt`
- **Purpose:** Python dependencies
- **Key packages:** `fastapi`, `uvicorn`, `openai`, `pydantic`

### 2.6 `backend/.env`
- **Purpose:** Environment variables (secrets)
- **Contains:** `OPENAI_API_KEY` - never commit this to git

---

## Step 3: Frontend (The Face)

The frontend displays the chat UI and sends messages to the backend.

### 3.1 `frontend/next.config.js` - START HERE

| Line | What it does |
|------|--------------|
| 3 | `output: "standalone"` - Enables optimized Docker builds |
| 5 | Gets backend URL from env var, defaults to `http://localhost:8000` |
| 7-10 | **KEY:** Rewrites `/api/*` → backend's `/api/*` |
| 11-18 | Also proxies `/docs` and `/openapi.json` to backend |

**Why rewrites matter:**
- Frontend code calls `/api/chat`
- Next.js intercepts and forwards to `http://localhost:8000/api/chat`
- This avoids CORS issues in development and hides the backend URL from browser

### 3.2 `frontend/app/layout.tsx`
- **Purpose:** Root layout wrapping all pages
- **What to look for:** Global styles, fonts, metadata

### 3.3 `frontend/app/(chat)/page.tsx`
- **Purpose:** The main chat page
- **What it does:** Renders the `<Chat />` component

### 3.4 `frontend/components/chat.tsx` - MOST IMPORTANT

| Lines | What it does |
|-------|--------------|
| 1 | `"use client"` - This component runs in browser, not server |
| 7 | **KEY IMPORT:** `useChat` from `@ai-sdk/react` - handles all chat logic |
| 14-23 | **`useChat()` hook** - returns: `messages`, `sendMessage`, `status`, `stop` |
| 28 | Local state for input text |
| 30 | `isLoading` - true when waiting for response or streaming |
| 32-38 | **`handleSubmit`** - calls `sendMessage()` with user input |
| 46 | Shows `<Overview>` when no messages yet |
| 48-55 | Maps through messages array, renders each with `<PreviewMessage>` |
| 57-59 | Shows "thinking" animation while waiting for AI |
| 68-78 | `<MultimodalInput>` - the text box and send button |

**The magic of `useChat()`:**
- Automatically calls `/api/chat` (which Next.js rewrites to backend)
- Handles streaming responses
- Updates `messages` array as new content arrives
- Manages loading states

### 3.5 `frontend/components/message.tsx`
- **Purpose:** Renders individual chat messages
- **Handles:** User messages, AI messages, loading states

### 3.6 `frontend/components/multimodal-input.tsx`
- **Purpose:** The text input box and send button
- **Features:** Text input, file attachments, submit handling

### 3.7 `frontend/package.json`
- **Purpose:** Node.js dependencies and scripts
- **Key scripts:** `dev`, `build`, `start`
- **Key packages:** `next`, `react`, `@ai-sdk/react`, `tailwindcss`

---

## Step 4: Docker Configuration (Deployment)

### 4.1 `docker-compose.yml` (Production)

| Section | What it does |
|---------|--------------|
| `services.frontend` | Builds from `frontend/Dockerfile`, exposes port 3000 |
| `services.backend` | Builds from `backend/Dockerfile`, exposes port 8000 |
| `depends_on: backend` | Frontend waits for backend to start first |
| `NEXT_PUBLIC_API_URL=http://backend:8000` | Frontend finds backend by Docker service name |
| `env_file: ./backend/.env` | Loads secrets from file |
| `networks: app-network` | Both services share same network |

### 4.2 `docker-compose.dev.yml` (Development)

Key differences from production:
- Uses `Dockerfile.dev` instead of `Dockerfile`
- Has `volumes` that mount local code into container
- Enables hot reload - changes reflect instantly

### 4.3 Dockerfile vs Dockerfile.dev

| Aspect | `Dockerfile` (Production) | `Dockerfile.dev` (Development) |
|--------|---------------------------|--------------------------------|
| **Purpose** | Optimized final image for deployment | Fast iteration with hot reload |
| **Image size** | Small (multi-stage, only runtime) | Larger (includes dev tools) |
| **Code changes** | Requires rebuild | Instantly reflected (volumes) |
| **When to use** | `docker-compose up` | `docker-compose -f docker-compose.dev.yml up` |

### 4.4 `backend/Dockerfile` (Production)
- **Base image:** `python:3.12-slim`
- **Steps:** Install deps → Copy code → Run uvicorn
- **No hot reload:** Code is baked into image

### 4.5 `backend/Dockerfile.dev` (Development)
- **Same base image** but runs with `--reload` flag
- **Used with volumes:** Code mounted from host, changes reflect instantly
- **Command:** `uvicorn src.main:app --reload`

### 4.6 `frontend/Dockerfile` (Production)
- **Multi-stage build:** deps → build → run
- **Key:** Uses `output: "standalone"` from Next.js for smaller images
- **Result:** Optimized production server

### 4.7 `frontend/Dockerfile.dev` (Development)
- **Single stage:** Just installs deps and runs `pnpm dev`
- **Hot reload:** Next.js dev server watches for file changes
- **Faster startup:** No build step needed

### When to Use Which

```
Local development WITHOUT Docker:
  → Run backend: cd backend && uvicorn src.main:app --reload --port 8000
  → Run frontend: cd frontend && pnpm dev

Local development WITH Docker:
  → docker-compose -f docker-compose.dev.yml up
  → Uses Dockerfile.dev files
  → Hot reload works via volume mounts

Production / Testing production build:
  → docker-compose up --build
  → Uses Dockerfile files
  → No hot reload, optimized images
```

---

## Complete Data Flow

```
User types "Hello" in browser
        ↓
frontend/components/chat.tsx
  → useChat() calls sendMessage({text: "Hello"})
        ↓
POST /api/chat (browser)
        ↓
frontend/next.config.js rewrites to http://backend:8000/api/chat
        ↓
backend/src/main.py handle_chat()
  → convert_to_openai_messages()
  → OpenAI API call (streaming)
        ↓
backend/src/utils/stream.py
  → yields SSE chunks
        ↓
frontend/components/chat.tsx
  → useChat() updates messages state
        ↓
frontend/components/message.tsx
  → renders AI response word-by-word
```

---

## Learning Path Summary

```
1. README.md               → What is this project?
2. backend/src/main.py     → How does the API work?
3. backend/src/utils/      → How is data processed?
4. frontend/next.config.js → How does frontend find backend?
5. frontend/components/chat.tsx → How does the UI work?
6. docker-compose.yml      → How do they run together?
```

---

## Key Concepts

### Environment Variables
- `OPENAI_API_KEY` - Backend needs this to call OpenAI
- `NEXT_PUBLIC_API_URL` - Frontend needs this to find backend

### Ports
- Frontend: 3000
- Backend: 8000

---

## Files to Edit for Common Tasks

| Task | File to edit |
|------|--------------|
| Change AI behavior/system prompt | `backend/src/main.py` |
| Add new AI tools (functions) | `backend/src/utils/tools.py` |
| Change chat UI appearance | `frontend/components/chat.tsx` |
| Change message rendering | `frontend/components/message.tsx` |
| Change input box | `frontend/components/multimodal-input.tsx` |
| Add new API endpoints | `backend/src/main.py` |
| Change backend URL | `frontend/.env.local` |

---

## Next Steps After Understanding

1. **Modify the system prompt** - `backend/src/main.py` or create a config
2. **Add new tools** - `backend/src/utils/tools.py`
3. **Change the UI** - `frontend/components/`
4. **Add new API endpoints** - `backend/src/main.py`
5. **Add database** - New files in `backend/src/`
