# Musician Assistant

A chat application with a Next.js frontend and FastAPI backend, designed as a monorepo with Docker support.

## Project Structure

```
├── frontend/          # Next.js application
│   ├── app/          # App router pages
│   ├── components/   # React components
│   ├── hooks/        # Custom hooks
│   └── lib/          # Utilities
├── backend/          # FastAPI application
│   └── src/          # Python source code
│       ├── main.py   # FastAPI entry point
│       └── utils/    # Utility modules
├── docker-compose.yml      # Production Docker setup
└── docker-compose.dev.yml  # Development Docker setup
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

### Vercel (Frontend Only)

1. Connect your repository to Vercel
2. Set the root directory to `frontend/`
3. Deploy the backend separately (see below)
4. Set `NEXT_PUBLIC_API_URL` to your backend URL

### Backend Deployment Options

- **Railway:** Connect repo, set root to `backend/`, add env vars
- **Fly.io:** Use the Dockerfile in `backend/`
- **Any Docker host:** Build and run the backend Docker image

## API Endpoints

- `POST /api/chat` - Chat endpoint with streaming response
- `GET /health` - Health check endpoint
- `GET /docs` - FastAPI auto-generated documentation
