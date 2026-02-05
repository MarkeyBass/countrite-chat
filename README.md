# Microservice Chatbot Template

> Production-ready chatbot template: Next.js + FastAPI + OpenAI, with Docker support and hot reload.

A monorepo chatbot template featuring streaming AI responses, function calling (tools), and separate frontend/backend containers.

## Features

- **Streaming responses** - See AI responses appear word-by-word
- **Function calling** - AI can execute tools (e.g., get weather)
- **Docker Compose** - One command to run everything
- **Hot reload** - Development with instant code changes
- **CORS configured** - Frontend and backend communicate seamlessly
- **TypeScript + Python** - Best of both worlds

## Project Structure

```
├── frontend/                 # Next.js application
│   ├── app/                 # App router pages
│   ├── components/          # React components
│   ├── Dockerfile           # Production build
│   └── Dockerfile.dev       # Development with hot reload
├── backend/                  # FastAPI application
│   ├── src/
│   │   ├── main.py          # API entry point
│   │   └── utils/           # Streaming, tools, prompts
│   ├── Dockerfile           # Production build
│   └── Dockerfile.dev       # Development with hot reload
├── docker-compose.yml        # Production setup
├── docker-compose.dev.yml    # Development setup
└── LEARNING_GUIDE.md         # Detailed codebase walkthrough
```

## Quick Start

### Option 1: Local Development (without Docker)

1. **Backend Setup:**
   ```bash
   cd backend
   python -m venv .venv
   source .venv/bin/activate  # On Windows: .venv\Scripts\activate
   pip install -r requirements.txt
   
   # Create .env file
   cp .env.example .env
   # Edit .env and add your OPENAI_API_KEY
   
   # Run the backend
   uvicorn src.main:app --reload --port 8000
   ```

2. **Frontend Setup:**
   ```bash
   cd frontend
   pnpm install
   pnpm dev
   ```

3. Open http://localhost:3000 in your browser.

### Option 2: Docker Compose (Development)

```bash
# Create backend .env file
cp backend/.env.example backend/.env
# Edit backend/.env and add your OPENAI_API_KEY

# Run with hot reload
docker-compose -f docker-compose.dev.yml up --build
```

### Option 3: Docker Compose (Production)

```bash
# Set your OpenAI API key
export OPENAI_API_KEY=your-api-key

# Create backend .env file
cp backend/.env.example backend/.env

# Run production build
docker-compose up --build
```

## Environment Variables

### Backend (`backend/.env`)

| Variable | Description | Required |
|----------|-------------|----------|
| `OPENAI_API_KEY` | Your OpenAI API key | Yes |
| `FRONTEND_URL` | Frontend URL for CORS | No (defaults included) |

### Frontend (`frontend/.env.local`)

| Variable | Description | Required |
|----------|-------------|----------|
| `NEXT_PUBLIC_API_URL` | Backend API URL | No (defaults to http://localhost:8000) |

## Deployment

### Frontend (Vercel)

1. Connect your repository to Vercel
2. Set the root directory to `frontend/`
3. Deploy the backend separately (see below)
4. Set `NEXT_PUBLIC_API_URL` to your backend URL

### Backend Options

| Platform | How to deploy |
|----------|---------------|
| **Railway** | Connect repo, set root to `backend/`, add env vars |
| **Fly.io** | Use the Dockerfile in `backend/` |
| **Render** | Connect repo, set root to `backend/` |
| **Any Docker host** | Build and run the backend Docker image |

## API Endpoints

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/api/chat` | POST | Chat with streaming response |
| `/health` | GET | Health check for containers |
| `/docs` | GET | FastAPI auto-generated docs |

## Adding New AI Tools

Edit `backend/src/utils/tools.py`:

```python
# 1. Add your function
def my_new_tool(param1: str, param2: int):
    # Your logic here
    return {"result": "..."}

# 2. Add to TOOL_DEFINITIONS
TOOL_DEFINITIONS.append({
    "type": "function",
    "function": {
        "name": "my_new_tool",
        "description": "What this tool does",
        "parameters": {
            "type": "object",
            "properties": {
                "param1": {"type": "string", "description": "..."},
                "param2": {"type": "integer", "description": "..."},
            },
            "required": ["param1", "param2"],
        },
    },
})

# 3. Add to AVAILABLE_TOOLS
AVAILABLE_TOOLS["my_new_tool"] = my_new_tool
```

## Learn More

See [LEARNING_GUIDE.md](LEARNING_GUIDE.md) for a detailed walkthrough of every file in this codebase.

## License

MIT
