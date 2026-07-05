# scripts/verify_chat.py

"""Verify what /api/chat actually did: which tool fired, with which arguments,
what the tool returned, and the final narration.

Reads the SSE stream from a running backend and prints the tool call so you can
confirm the model used get_traffic_brief with the right parameters (and isn't
inventing numbers).

Run (backend must be running, default http://localhost:8000):
    python scripts/verify_chat.py
    python scripts/verify_chat.py "give me the monthly report for the past 6 months"
"""

import json
import os
import sys

import requests

BASE_URL = os.getenv("BACKEND_URL", "http://localhost:8000")


def verify(message: str):
    body = {"messages": [{"role": "user", "parts": [{"type": "text", "text": message}]}]}

    tool_calls = []   # (name, raw_args_from_model)
    tool_output = None
    narration = ""

    with requests.post(f"{BASE_URL}/api/chat", json=body, stream=True, timeout=120) as resp:
        resp.raise_for_status()
        for line in resp.iter_lines(decode_unicode=True):
            if not line or not line.startswith("data: "):
                continue
            payload = line[len("data: "):]
            if payload == "[DONE]":
                break
            event = json.loads(payload)
            etype = event.get("type")
            if etype == "tool-input-available":
                tool_calls.append((event["toolName"], event["input"]))
            elif etype == "tool-output-available":
                tool_output = event["output"]
            elif etype == "text-delta":
                narration += event["delta"]

    print(f"USER: {message}\n")

    if not tool_calls:
        print("No tool was called. The model answered from the prompt alone.")
    for name, args in tool_calls:
        print(f"TOOL CALLED: {name}")
        print(f"  args the model sent: {json.dumps(args)}")

    if isinstance(tool_output, dict):
        print("\nTOOL OUTPUT:")
        print(f"  keys: {list(tool_output)}")
        print(f"  meta (effective params): {json.dumps(tool_output.get('meta'))}")
        series = tool_output.get("series")
        if isinstance(series, list):
            print(f"  series: {len(series)} buckets; first={json.dumps(series[0]) if series else '—'}")

    print("\nNARRATION:")
    print(narration.strip() or "(none)")


if __name__ == "__main__":
    message = sys.argv[1] if len(sys.argv) > 1 else "What's happening with foot traffic?"
    verify(message)
