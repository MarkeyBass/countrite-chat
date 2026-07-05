import logging
from typing import Literal

import requests
from pydantic import BaseModel, Field

try:  # works both as a package (src.utils.tools) and when run directly
    from ..brief import build_brief, DEFAULT_LOCATION_ID
except ImportError:
    from brief import build_brief, DEFAULT_LOCATION_ID

logger = logging.getLogger("countrite.tools")


class BriefParams(BaseModel):
    """Validated arguments for the get_traffic_brief tool."""

    # Default 90 days so data-quality alerts surface by default; the LLM may pass
    # a smaller window when the user asks (e.g. "last 30 days" -> days=30).
    days: int = Field(90, ge=1, le=365)
    granularity: Literal["day", "week", "month"] = "day"


def get_traffic_brief(**kwargs):
    """Validate args, then build a foot-traffic brief for the demo location."""
    params = BriefParams(**kwargs)
    # Verification log: shows exactly what the model asked for, after validation.
    logger.info(
        "get_traffic_brief called: raw_args=%s -> validated days=%s granularity=%s",
        kwargs, params.days, params.granularity,
    )
    return build_brief(days=params.days, granularity=params.granularity, location_id=DEFAULT_LOCATION_ID)


def get_current_weather(latitude, longitude):
    # Format the URL with proper parameter substitution
    url = f"https://api.open-meteo.com/v1/forecast?latitude={latitude}&longitude={longitude}&current=temperature_2m&hourly=temperature_2m&daily=sunrise,sunset&timezone=auto"

    try:
        # Make the API call
        response = requests.get(url)

        # Raise an exception for bad status codes
        response.raise_for_status()

        # Return the JSON response
        return response.json()

    except requests.RequestException as e:
        # Handle any errors that occur during the request
        print(f"Error fetching weather data: {e}")
        return None


TOOL_DEFINITIONS = [
    {
        "type": "function",
        "function": {
            "name": "get_traffic_brief",
            "description": (
                "Fetch a foot-traffic brief for the CountRite Demo location over a recent window. "
                "Returns entry/exit totals, exit-capture rate, per-weekday pattern, and flagged "
                "data-quality issues like sensor dropouts. Default window is the last 90 days."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "days": {
                        "type": "integer",
                        "description": "Size of the recent window in days (1-365). Defaults to 90.",
                    },
                    "granularity": {
                        "type": "string",
                        "enum": ["day", "week", "month"],
                        "description": "Bucket size for the series. Defaults to day.",
                    },
                },
                "required": [],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_current_weather",
            "description": "Get the current weather at a location",
            "parameters": {
                "type": "object",
                "properties": {
                    "latitude": {
                        "type": "number",
                        "description": "The latitude of the location",
                    },
                    "longitude": {
                        "type": "number",
                        "description": "The longitude of the location",
                    },
                },
                "required": ["latitude", "longitude"],
            },
        },
    },
]


AVAILABLE_TOOLS = {
    "get_traffic_brief": get_traffic_brief,
    "get_current_weather": get_current_weather,
}
