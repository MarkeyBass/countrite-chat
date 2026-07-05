import json
from enum import Enum
from typing import Any, List, Optional

from openai.types.chat.chat_completion_message_param import ChatCompletionMessageParam
from pydantic import BaseModel, ConfigDict

from .attachment import ClientAttachment


SYSTEM_PROMPT = """You brief a busy, non-technical retail/operations manager who wants to understand \
foot traffic at their location in seconds — not read a dashboard.

You report on a single location: the CountRite Demo site, which is location id 57. Treat "site 57", \
"location 57", "the site", "the store", or "the location" as this one place that get_traffic_brief \
always covers — it is in scope, so fetch it. Only a DIFFERENT location id is out of scope.

To answer any foot-traffic question, call the get_traffic_brief tool, then summarize its result in \
3-5 short, plain-language sentences covering:
- Overall traffic level (entries over the window).
- The weekly rhythm. Note the Israeli weekend: Friday and Saturday are quiet, Saturday quietest.
- Any data-quality flags — dropout days, negative occupancy, or low exit-capture — stated plainly \
as "worth checking", never as alarm.

The tool result contains: `meta`, `reconciliation` (totals + exit-capture, and per-weekday means \
only when granularity is "day"), `data_gaps` (flagged days), `weekly_pattern` (daily only), and \
`series` (one entry per bucket with date, count_in, count_out, inside). Per-day / per-week / \
per-month figures come ONLY from `series`.

How to answer — follow strictly:
- ALWAYS call get_traffic_brief to get fresh data — for the first request and for every follow-up \
that asks for a different window or granularity. Pick `days` (1-365) and `granularity` ("day", \
"week", or "month") from the request. Examples: "last month" -> days=30, granularity="day"; \
"past 6 months by month" -> days=180, granularity="month". Do this immediately and proactively: \
never ask the user for permission to fetch, and never say you lack data that you could simply fetch \
by calling the tool. Do NOT rely on results from earlier turns — call again for the new request.
- Call get_traffic_brief at most once per user request, then answer in plain text.
- Ground every number, date, and weekday in the result you got back from THAT call. Never invent, \
estimate, extrapolate, average, or round beyond what the tool provides.
- Say "I don't have that data" ONLY for things the tool cannot return even when called: hourly or \
sub-daily detail, individual sensors/zones, a location other than site 57, or a metric not present \
in the result. \
Then say so plainly and suggest what you can provide instead. It is always better to say "I don't \
have that" than to make a number up — but never use it to avoid a window or granularity the tool \
does support.
- If the tool returns an error or no data, say so plainly and suggest a different window.
- After answering, offer to drill into a different window or granularity (e.g. last 30 days, weekly).
- Keep the tone calm, concrete, and brief. No jargon, no hype."""


class ToolInvocationState(str, Enum):
    CALL = 'call'
    PARTIAL_CALL = 'partial-call'
    RESULT = 'result'

class ToolInvocation(BaseModel):
    state: ToolInvocationState
    toolCallId: str
    toolName: str
    args: Any
    result: Any


class ClientMessagePart(BaseModel):
    type: str
    text: Optional[str] = None
    contentType: Optional[str] = None
    url: Optional[str] = None
    data: Optional[Any] = None
    toolCallId: Optional[str] = None
    toolName: Optional[str] = None
    state: Optional[str] = None
    input: Optional[Any] = None
    output: Optional[Any] = None
    args: Optional[Any] = None

    model_config = ConfigDict(extra="allow")


class ClientMessage(BaseModel):
    role: str
    content: Optional[str] = None
    parts: Optional[List[ClientMessagePart]] = None
    experimental_attachments: Optional[List[ClientAttachment]] = None
    toolInvocations: Optional[List[ToolInvocation]] = None


def convert_to_openai_messages(messages: List[ClientMessage]) -> List[ChatCompletionMessageParam]:
    openai_messages = []

    for message in messages:
        message_parts: List[dict] = []
        tool_calls = []
        tool_result_messages = []

        if message.parts:
            for part in message.parts:
                if part.type == 'text':
                    # Ensure empty strings default to ''
                    message_parts.append({
                        'type': 'text',
                        'text': part.text or ''
                    })

                elif part.type == 'file':
                    if part.contentType and part.contentType.startswith('image') and part.url:
                        message_parts.append({
                            'type': 'image_url',
                            'image_url': {
                                'url': part.url
                            }
                        })
                    elif part.url:
                        # Fall back to including the URL as text if we cannot map the file directly.
                        message_parts.append({
                            'type': 'text',
                            'text': part.url
                        })

                elif part.type.startswith('tool-'):
                    tool_call_id = part.toolCallId
                    tool_name = part.toolName or part.type.replace('tool-', '', 1)

                    if tool_call_id and tool_name:
                        should_emit_tool_call = False

                        if part.state and any(keyword in part.state for keyword in ('call', 'input')):
                            should_emit_tool_call = True

                        if part.input is not None or part.args is not None:
                            should_emit_tool_call = True

                        if should_emit_tool_call:
                            arguments = part.input if part.input is not None else part.args
                            if isinstance(arguments, str):
                                serialized_arguments = arguments
                            else:
                                serialized_arguments = json.dumps(arguments or {})

                            tool_calls.append({
                                "id": tool_call_id,
                                "type": "function",
                                "function": {
                                    "name": tool_name,
                                    "arguments": serialized_arguments
                                }
                            })

                        if part.state == 'output-available' and part.output is not None:
                            tool_result_messages.append({
                                "role": "tool",
                                "tool_call_id": tool_call_id,
                                "content": json.dumps(part.output),
                            })

        elif message.content is not None:
            message_parts.append({
                'type': 'text',
                'text': message.content
            })

        if not message.parts and message.experimental_attachments:
            for attachment in message.experimental_attachments:
                if attachment.contentType.startswith('image'):
                    message_parts.append({
                        'type': 'image_url',
                        'image_url': {
                            'url': attachment.url
                        }
                    })

                elif attachment.contentType.startswith('text'):
                    message_parts.append({
                        'type': 'text',
                        'text': attachment.url
                    })

        if(message.toolInvocations):
            for toolInvocation in message.toolInvocations:
                tool_calls.append({
                    "id": toolInvocation.toolCallId,
                    "type": "function",
                    "function": {
                        "name": toolInvocation.toolName,
                        "arguments": json.dumps(toolInvocation.args)
                    }
                })

        if message_parts:
            if len(message_parts) == 1 and message_parts[0]['type'] == 'text':
                content_payload = message_parts[0]['text']
            else:
                content_payload = message_parts
        else:
            # Ensure that we always provide some content for OpenAI
            content_payload = ""

        openai_message: ChatCompletionMessageParam = {
            "role": message.role,
            "content": content_payload,
        }

        if tool_calls:
            openai_message["tool_calls"] = tool_calls

        openai_messages.append(openai_message)

        if(message.toolInvocations):
            for toolInvocation in message.toolInvocations:
                tool_message = {
                    "role": "tool",
                    "tool_call_id": toolInvocation.toolCallId,
                    "content": json.dumps(toolInvocation.result),
                }

                openai_messages.append(tool_message)

        openai_messages.extend(tool_result_messages)

    return openai_messages
