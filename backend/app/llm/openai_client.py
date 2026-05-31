"""OpenAI client using the Responses API with native web_search tool."""

from __future__ import annotations
import json
import asyncio
from typing import AsyncGenerator
from openai import AsyncOpenAI
from app.config import settings
from app.llm.prompts import SYSTEM_PROMPT, TITLE_GENERATION_PROMPT
from app.tools.registry import get_all_tool_schemas, execute_tool

client = AsyncOpenAI(api_key=settings.openai_api_key)


async def generate_chat_title(user_message: str) -> str:
    """Generate a short title for a chat based on the first message."""
    try:
        response = await client.responses.create(
            model="gpt-4o-mini",
            input=TITLE_GENERATION_PROMPT.format(message=user_message),
        )
        title = response.output_text.strip().strip('"\'')
        return title[:60] if title else "New Chat"
    except Exception:
        words = user_message.split()[:6]
        return " ".join(words)


def _build_tools():
    """Build the combined tools list (native web_search + custom function tools)."""
    custom_tools = get_all_tool_schemas()
    return [
        {
            "type": "web_search",
            "user_location": {
                "type": "approximate",
                "country": settings.default_location_code,
                "city": settings.default_location_city,
                "region": settings.default_location_city,
            },
            "search_context_size": "medium",
        },
    ] + custom_tools


# ─────────────────────────────────────────────────────────────────
# Phase 1: Evidence Gathering  (tools + web_search, suppress text)
# ─────────────────────────────────────────────────────────────────

async def gather_evidence(
    messages: list[dict],
    cancel_event: asyncio.Event | None = None,
) -> AsyncGenerator[dict, None]:
    """
    Run the tool-calling loop to gather evidence. Text output from the
    model is captured silently — NOT streamed to the user.

    Yields:
      activity, tool_call, tool_result, web_search_result  (as before)

    The final event is always:
      {"type": "evidence_gathered", "captured_text": "...", "response_id": "..."}
    """
    all_tools = _build_tools()
    input_messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
    ] + messages

    max_iterations = 5
    iteration = 0
    prev_response_id = None
    pending_tool_outputs = None
    captured_text = ""

    while iteration < max_iterations:
        iteration += 1

        if cancel_event and cancel_event.is_set():
            yield {"type": "error", "message": "Request cancelled"}
            return

        try:
            params = {
                "model": settings.openai_model,
                "tools": all_tools,
                "temperature": 0.3,
            }
            if prev_response_id and pending_tool_outputs:
                params["previous_response_id"] = prev_response_id
                params["input"] = pending_tool_outputs
            else:
                params["input"] = input_messages

            stream = client.responses.stream(**params)
        except Exception as e:
            yield {"type": "error", "message": f"OpenAI API error: {str(e)}"}
            return

        has_function_calls = False
        function_calls: dict[str, dict] = {}
        response_id = None

        try:
            async with stream as s:
                async for event in s:
                    if cancel_event and cancel_event.is_set():
                        yield {"type": "error", "message": "Request cancelled"}
                        return

                    event_type = event.type

                    if event_type == "response.created":
                        if hasattr(event, 'response') and event.response:
                            response_id = event.response.id

                    elif event_type == "response.output_item.added":
                        item = event.item
                        if item.type == "web_search_call":
                            yield {"type": "activity", "step": "web_search", "label": "Searching the web", "status": "active"}
                        elif item.type == "reasoning":
                            yield {"type": "activity", "step": "reasoning", "label": "Analyzing your request", "status": "active"}
                        elif item.type == "function_call":
                            func_name = getattr(item, 'name', '') or ''
                            yield {"type": "activity", "step": func_name, "label": _tool_label(func_name), "status": "active"}
                            yield {"type": "tool_call", "name": func_name, "arguments": ""}
                            has_function_calls = True
                            function_calls[item.id] = {
                                "call_id": item.call_id if hasattr(item, 'call_id') else item.id,
                                "name": func_name,
                                "arguments": "",
                            }

                    elif event_type == "response.output_item.done":
                        item = event.item
                        if item.type == "web_search_call":
                            yield {"type": "activity", "step": "web_search", "label": "Searching the web", "status": "done"}
                        elif item.type == "reasoning":
                            yield {"type": "activity", "step": "reasoning", "label": "Analyzing your request", "status": "done"}
                        elif item.type == "function_call":
                            func_name = getattr(item, 'name', '') or ''
                            if item.id in function_calls:
                                function_calls[item.id]["arguments"] = getattr(item, 'arguments', '') or ''
                            yield {"type": "activity", "step": func_name, "label": _tool_label(func_name), "status": "done"}

                    # --- Text: capture silently, do NOT stream to user ---
                    elif event_type == "response.output_text.delta":
                        captured_text += event.delta

                    # --- Collect web_search citations ---
                    elif event_type == "response.completed":
                        if hasattr(event, 'response') and event.response:
                            response_id = event.response.id
                            try:
                                for item in (event.response.output or []):
                                    if item.type == "message" and hasattr(item, 'content'):
                                        for content_block in (item.content or []):
                                            if hasattr(content_block, 'annotations'):
                                                for ann in (content_block.annotations or []):
                                                    if hasattr(ann, 'url'):
                                                        yield {
                                                            "type": "web_search_result",
                                                            "url": ann.url,
                                                            "title": getattr(ann, 'title', ''),
                                                        }
                            except Exception:
                                pass

        except Exception as e:
            yield {"type": "error", "message": f"Stream error: {str(e)}"}
            return

        # Execute function calls if any
        if has_function_calls and function_calls and response_id:
            pending_tool_outputs = []
            prev_response_id = response_id
            for _, fc in function_calls.items():
                tool_name = fc["name"]
                tool_args = fc["arguments"]
                call_id = fc["call_id"]
                result_str, tool_event = await execute_tool(tool_name, tool_args)
                yield {
                    "type": "tool_result",
                    "name": tool_name,
                    "result": result_str[:1000],
                    "event": tool_event.model_dump(),
                }
                pending_tool_outputs.append({
                    "type": "function_call_output",
                    "call_id": call_id,
                    "output": result_str,
                })
            continue

        # No function calls — evidence gathered
        yield {
            "type": "evidence_gathered",
            "captured_text": captured_text,
            "response_id": response_id or "",
        }
        return

    yield {"type": "error", "message": "Maximum tool call iterations reached"}


# ─────────────────────────────────────────────────────────────────
# Phase 3: Final Response Generation  (with latent context injected)
# ─────────────────────────────────────────────────────────────────

async def stream_final_response(
    messages: list[dict],
    latent_context: str,
    cancel_event: asyncio.Event | None = None,
) -> AsyncGenerator[dict, None]:
    """
    Generate the final answer with latent reasoning context injected.
    The model gets the full conversation + a latent-conditioned system supplement.

    Yields:
      {"type": "token", "content": "..."}
      {"type": "web_search_result", ...}   (if model does further search)
      {"type": "done"}
    """
    # Build input with latent context injected as an additional system message
    latent_supplement = {
        "role": "developer",
        "content": (
            "## Latent Reasoning Context\n"
            "Before generating your response, a latent discovery analysis was performed. "
            "The following latent variables and dependencies were identified. "
            "Use this analysis to improve your response accuracy.\n\n"
            f"{latent_context}\n\n"
            "CRITICAL RULES:\n"
            "1. Incorporate these insights naturally into your response.\n"
            "2. Do NOT mention 'latent variables' or 'latent reasoning' explicitly.\n"
            "3. If a 'Bayesian Confidence' percentage is stated above, you MUST use "
            "EXACTLY that percentage as your **Confidence: X%** at the end of your response. "
            "Do NOT override it with your own estimate. It is the single source of truth.\n"
            "4. The reason line under the confidence should briefly explain the key "
            "latent factors that drove this confidence level."
        ),
    }

    input_messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
        latent_supplement,
    ] + messages

    # This call has web_search available but no function tools
    # (evidence was already gathered in Phase 1)
    tools = [
        {
            "type": "web_search",
            "user_location": {
                "type": "approximate",
                "country": settings.default_location_code,
                "city": settings.default_location_city,
                "region": settings.default_location_city,
            },
            "search_context_size": "medium",
        },
    ]

    try:
        stream = client.responses.stream(
            model=settings.openai_model,
            input=input_messages,
            tools=tools,
            temperature=0.3,
        )
    except Exception as e:
        yield {"type": "error", "message": f"OpenAI API error: {str(e)}"}
        return

    content_started = False

    try:
        async with stream as s:
            async for event in s:
                if cancel_event and cancel_event.is_set():
                    yield {"type": "error", "message": "Request cancelled"}
                    return

                event_type = event.type

                if event_type == "response.output_text.delta":
                    if not content_started:
                        content_started = True
                        yield {"type": "activity", "step": "streaming", "label": "Generating response", "status": "active"}
                    yield {"type": "token", "content": event.delta}

                elif event_type == "response.output_text.done":
                    if content_started:
                        yield {"type": "activity", "step": "streaming", "label": "Generating response", "status": "done"}

                elif event_type == "response.completed":
                    if hasattr(event, 'response') and event.response:
                        try:
                            for item in (event.response.output or []):
                                if item.type == "message" and hasattr(item, 'content'):
                                    for cb in (item.content or []):
                                        if hasattr(cb, 'annotations'):
                                            for ann in (cb.annotations or []):
                                                if hasattr(ann, 'url'):
                                                    yield {
                                                        "type": "web_search_result",
                                                        "url": ann.url,
                                                        "title": getattr(ann, 'title', ''),
                                                    }
                        except Exception:
                            pass

    except Exception as e:
        yield {"type": "error", "message": f"Stream error: {str(e)}"}
        return

    yield {"type": "done"}


def _tool_label(tool_name: str) -> str:
    """Human-readable label for a tool."""
    labels = {
        "web_search": "Searching the web",
        "get_user_location": "Checking your location",
        "get_current_time": "Getting current time",
        "classify_incident": "Classifying the incident",
        "rank_sources": "Ranking sources by credibility",
        "select_response_mode": "Determining response mode",
        "check_rumor": "Verifying claim against sources",
    }
    return labels.get(tool_name, f"Running {tool_name}")
