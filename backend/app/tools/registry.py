"""Tool registry — maps tool names to handlers and provides OpenAI function schemas."""

from __future__ import annotations
import json
import time
from datetime import datetime, timezone
from typing import Any, Callable, Coroutine
from app.storage.models import ToolEvent

# Global tool store
_tools: dict[str, dict] = {}


def register_tool(
    name: str,
    description: str,
    parameters: dict,
    handler: Callable[..., Coroutine[Any, Any, dict]],
):
    """Register a tool with its schema and handler."""
    # Use the flat Responses API format (not the nested Chat Completions format)
    _tools[name] = {
        "schema": {
            "type": "function",
            "name": name,
            "description": description,
            "parameters": parameters,
        },
        "handler": handler,
    }


def get_all_tool_schemas() -> list[dict]:
    """Return OpenAI-compatible tool schemas for all registered tools."""
    return [tool["schema"] for tool in _tools.values()]


async def execute_tool(name: str, arguments: str) -> tuple[str, ToolEvent]:
    """Execute a tool by name with JSON arguments string. Returns result string and event."""
    if name not in _tools:
        return json.dumps({"error": f"Unknown tool: {name}"}), ToolEvent(
            tool_name=name, result_summary=f"Error: Unknown tool {name}"
        )

    try:
        args = json.loads(arguments) if arguments else {}
    except json.JSONDecodeError:
        args = {}

    start = time.time()
    try:
        result = await _tools[name]["handler"](**args)
        duration_ms = int((time.time() - start) * 1000)
        result_str = json.dumps(result)

        event = ToolEvent(
            tool_name=name,
            arguments=args,
            result_summary=result_str[:500],
            timestamp=datetime.now(timezone.utc).isoformat(),
            duration_ms=duration_ms,
        )
        return result_str, event
    except Exception as e:
        duration_ms = int((time.time() - start) * 1000)
        error_result = json.dumps({"error": str(e)})
        event = ToolEvent(
            tool_name=name,
            arguments=args,
            result_summary=f"Error: {str(e)[:200]}",
            timestamp=datetime.now(timezone.utc).isoformat(),
            duration_ms=duration_ms,
        )
        return error_result, event


def init_all_tools():
    """Import and register all tools."""
    # Note: web_search is handled natively by OpenAI's Responses API,
    # so it is NOT registered as a custom function tool.
    from app.tools import user_location, time_now
    from app.tools import incident_classifier, source_ranker, response_mode, rumor_check

    user_location.register()
    time_now.register()
    incident_classifier.register()
    source_ranker.register()
    response_mode.register()
    rumor_check.register()
