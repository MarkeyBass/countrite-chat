"""Minimal FastAPI app for the CountRite backend.

Two endpoints:
- GET /brief — wires the fetch (countrite_client) → parse (models) → analyse
  (analytics) chain into a single foot-traffic brief.
- POST /api/chat — streaming chat with tool calling (OpenAI).
Plus GET /health. No auth, no database.
"""

from __future__ import annotations

import logging
import os
from typing import List

from dotenv import load_dotenv
from fastapi import FastAPI, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, StreamingResponse
from openai import OpenAI
from pydantic import BaseModel

try:  # works both as a package (src.main) and when run directly
    from .brief import build_brief, DEFAULT_LOCATION_ID
    from .utils.prompt import SYSTEM_PROMPT, ClientMessage, convert_to_openai_messages
    from .utils.stream import patch_response_with_headers, stream_text
    from .utils.tools import AVAILABLE_TOOLS, TOOL_DEFINITIONS
except ImportError:
    from brief import build_brief, DEFAULT_LOCATION_ID
    from utils.prompt import SYSTEM_PROMPT, ClientMessage, convert_to_openai_messages
    from utils.stream import patch_response_with_headers, stream_text
    from utils.tools import AVAILABLE_TOOLS, TOOL_DEFINITIONS

# Load environment variables
load_dotenv()

# Ensure application logs (e.g. tool-call verification) reach the console.
logging.basicConfig(level=logging.INFO)

ALLOWED_GRANULARITIES = ("day", "week", "month")

app = FastAPI(title="CountRite Brief API")

# CORS configuration - allow frontend to communicate with backend
origins = [
    "http://localhost:3000",
    "http://127.0.0.1:3000",
    "http://frontend:3000",  # Docker service name
]

# Add any additional origins from environment
if os.getenv("FRONTEND_URL"):
    origins.append(os.getenv("FRONTEND_URL"))

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class ChatRequest(BaseModel):
    messages: List[ClientMessage]


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/api/chat")
async def handle_chat(request: ChatRequest, protocol: str = Query("data")):
    """Handle chat requests with streaming response."""
    messages = request.messages
    openai_messages = [{"role": "system", "content": SYSTEM_PROMPT}]
    openai_messages += convert_to_openai_messages(messages)

    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        raise ValueError("OPENAI_API_KEY environment variable is not set")

    client = OpenAI(api_key=api_key)
    response = StreamingResponse(
        stream_text(
            client, openai_messages, TOOL_DEFINITIONS, AVAILABLE_TOOLS, protocol
        ),
        media_type="text/event-stream",
    )
    return patch_response_with_headers(response, protocol)


@app.get("/brief")
def brief(
    days: int = Query(30, ge=1, le=365, description="Window size ending today"),
    granularity: str = Query("day", description="day | week | month"),
    location_id: int = Query(DEFAULT_LOCATION_ID),
):
    if granularity not in ALLOWED_GRANULARITIES:
        return JSONResponse(
            status_code=400,
            content={
                "error": "invalid_granularity",
                "detail": f"granularity must be one of {ALLOWED_GRANULARITIES}",
            },
        )

    result = build_brief(days=days, granularity=granularity, location_id=location_id)

    # Preserve the endpoint's HTTP status codes: fetch failure -> 502, others -> 200.
    if result.get("error") == "fetch_failed":
        return JSONResponse(status_code=502, content=result)
    return result
