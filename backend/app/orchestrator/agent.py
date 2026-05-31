"""Main orchestration agent — coordinates the full response pipeline.

Pipeline:
  1. Save message, init memory
  2. Phase 1: Gather evidence (tools + web search, suppress response text)
  3. Phase 2: Latent discovery (stream raw CoT, emit artifact)
  4. Phase 3: Generate final response (with latent context injected)
  5. Extract confidence, reasoning, sources, save to DB
"""

from __future__ import annotations
import json
import uuid
import asyncio
from datetime import datetime, timezone
from typing import AsyncGenerator

from app.orchestrator.state import AgentState
from app.llm.openai_client import gather_evidence, stream_final_response, generate_chat_title
from app.llm.latent_discovery import (
    run_latent_discovery, build_evidence_bundle, build_latent_summary,
)
from app.memory import session_memory
from app.storage import chat_store
from app.storage.models import (
    Message, Source, ToolEvent, ReasoningSummary, ConfidenceScore,
    LatentReasoningArtifact,
)


async def handle_chat_message(
    chat_id: str,
    user_message: str,
    cancel_event: asyncio.Event | None = None,
    max_latent_variables: int = 4,
) -> AsyncGenerator[dict, None]:
    """
    Full orchestration loop for a chat message.
    Yields SSE-compatible event dicts.
    """
    state = AgentState(
        chat_id=chat_id,
        message_id=str(uuid.uuid4()),
        user_message=user_message,
    )

    # ═══════════════════════════════════════════════════════
    #  Step 1: Ensure chat exists, save user message, memory
    # ═══════════════════════════════════════════════════════
    is_new_chat = not session_memory.session_exists(chat_id)

    if is_new_chat:
        title = await generate_chat_title(user_message)
        await chat_store.ensure_chat_exists(chat_id, title)
        yield {"type": "chat_title", "title": title}
    else:
        await chat_store.ensure_chat_exists(chat_id)

    user_msg = Message(
        id=str(uuid.uuid4()),
        chat_id=chat_id,
        role="user",
        content=user_message,
        timestamp=datetime.now(timezone.utc).isoformat(),
    )
    await chat_store.save_message(user_msg)
    session_memory.add_message(chat_id, "user", user_message)

    # ═══════════════════════════════════════════════════════
    #  Step 2: Understanding activity
    # ═══════════════════════════════════════════════════════
    yield {"type": "activity", "step": "understanding", "label": "Understanding your request", "status": "active"}
    await asyncio.sleep(0.3)
    yield {"type": "activity", "step": "understanding", "label": "Understanding your request", "status": "done"}

    # ═══════════════════════════════════════════════════════
    #  Phase 1: Gather Evidence (tools + web search)
    #  Text output is suppressed — user sees only tool activity
    # ═══════════════════════════════════════════════════════
    messages = session_memory.get_messages(chat_id)
    all_tool_events: list[ToolEvent] = []
    all_sources: list[Source] = []

    async for event in gather_evidence(messages, cancel_event):
        if event["type"] == "activity":
            yield event

        elif event["type"] == "tool_call":
            yield event

        elif event["type"] == "tool_result":
            tool_event_data = event.get("event", {})
            tool_event = ToolEvent(**tool_event_data)
            all_tool_events.append(tool_event)
            yield event

        elif event["type"] == "web_search_result":
            url = event.get("url", "")
            title = event.get("title", "")
            if url:
                domain = ""
                try:
                    domain = url.split("/")[2].replace("www.", "")
                except (IndexError, AttributeError):
                    pass
                all_sources.append(Source(
                    title=title or domain,
                    url=url,
                    snippet="",
                    source_name=domain,
                    published_date="",
                    relevance_score=0.8,
                ))

        elif event["type"] == "evidence_gathered":
            # Evidence phase complete; captured text is discarded
            pass

        elif event["type"] == "error":
            yield event
            return

    # ═══════════════════════════════════════════════════════
    #  Phase 2: Latent Discovery (raw CoT streaming)
    #  Streams raw reasoning tokens, then emits structured artifact
    # ═══════════════════════════════════════════════════════
    yield {"type": "activity", "step": "latent_discovery", "label": "Discovering latent factors", "status": "active"}

    # Build the rich evidence bundle with aggregated X node
    evidence_bundle, x_node = build_evidence_bundle(
        user_message=user_message,
        messages=messages,
        tool_events=all_tool_events,
        sources=all_sources,
        hazard_type=state.hazard_type,
        response_mode=state.response_mode,
    )

    latent_artifact: LatentReasoningArtifact | None = None

    async for latent_event in run_latent_discovery(
        evidence_bundle=evidence_bundle,
        x_node=x_node,
        max_latent_vars=max_latent_variables,
        cancel_event=cancel_event,
    ):
        if latent_event["type"] == "latent_cot":
            # Raw chain-of-thought token — frontend will show/hide
            yield latent_event
        elif latent_event["type"] == "latent_progress":
            yield latent_event
        elif latent_event["type"] == "latent_artifact":
            artifact_data = latent_event.get("data", {})
            latent_artifact = LatentReasoningArtifact(**artifact_data)
            state.latent_reasoning = latent_artifact
            yield latent_event

    yield {"type": "activity", "step": "latent_discovery", "label": "Discovering latent factors", "status": "done"}

    # ═══════════════════════════════════════════════════════
    #  Phase 3: Generate Final Response (latent-conditioned)
    #  Feeds the latent artifact summary into the response prompt
    # ═══════════════════════════════════════════════════════
    latent_context = ""
    if latent_artifact:
        latent_context = build_latent_summary(latent_artifact)

    full_content = ""

    async for resp_event in stream_final_response(messages, latent_context, cancel_event):
        if resp_event["type"] == "token":
            full_content += resp_event["content"]
            yield resp_event

        elif resp_event["type"] == "activity":
            yield resp_event

        elif resp_event["type"] == "web_search_result":
            url = resp_event.get("url", "")
            title = resp_event.get("title", "")
            if url:
                domain = ""
                try:
                    domain = url.split("/")[2].replace("www.", "")
                except (IndexError, AttributeError):
                    pass
                all_sources.append(Source(
                    title=title or domain,
                    url=url,
                    snippet="",
                    source_name=domain,
                    published_date="",
                    relevance_score=0.8,
                ))

        elif resp_event["type"] == "error":
            yield resp_event
            return

        elif resp_event["type"] == "done":
            pass

    # ═══════════════════════════════════════════════════════
    #  Step 5: Extract confidence, reasoning, sources, save
    #  Bayesian confidence overrides heuristic when available
    # ═══════════════════════════════════════════════════════
    # Use Bayesian posterior as primary confidence if available
    if latent_artifact and latent_artifact.bayesian_result:
        br = latent_artifact.bayesian_result
        confidence = ConfidenceScore(
            score=br.posterior_confidence_pct,
            reason=f"Bayesian P(Y|Z,X)={br.posterior_confidence:.4f} from {len(latent_artifact.latent_nodes)} latent factors",
        )
    else:
        confidence = _extract_confidence(full_content)

    if confidence:
        yield {"type": "confidence", "score": confidence.score, "reason": confidence.reason}

    reasoning = _build_reasoning_summary(state, all_tool_events, all_sources)
    if reasoning:
        yield {"type": "reasoning", "data": reasoning.model_dump()}

    if all_sources:
        yield {"type": "sources", "data": [s.model_dump() for s in all_sources[:8]]}

    # Save assistant message with latent reasoning
    assistant_msg = Message(
        id=state.message_id,
        chat_id=chat_id,
        role="assistant",
        content=full_content,
        timestamp=datetime.now(timezone.utc).isoformat(),
        confidence=confidence,
        sources=all_sources,
        tool_events=all_tool_events,
        reasoning_summary=reasoning,
        latent_reasoning=latent_artifact,
        response_mode=state.response_mode,
        hazard_type=state.hazard_type,
    )
    await chat_store.save_message(assistant_msg)

    session_memory.add_message(chat_id, "assistant", full_content)

    yield {"type": "done", "chat_id": chat_id, "message_id": state.message_id}


def _extract_confidence(content: str) -> ConfidenceScore | None:
    """Extract confidence score from the response content."""
    import re

    match = re.search(r"\*?\*?Confidence:\s*(\d{1,3})%\*?\*?", content, re.IGNORECASE)
    if not match:
        return ConfidenceScore(score=50, reason="Confidence not explicitly stated in response")

    score = min(100, max(0, int(match.group(1))))

    reason_match = re.search(
        r"Confidence:\s*\d{1,3}%\*?\*?\s*\n\s*\*([^*]+)\*",
        content,
        re.IGNORECASE,
    )
    reason = reason_match.group(1).strip() if reason_match else ""

    return ConfidenceScore(score=score, reason=reason)


def _build_reasoning_summary(
    state: AgentState,
    tool_events: list[ToolEvent],
    sources: list[Source],
) -> ReasoningSummary:
    """Build a structured reasoning summary from the orchestration state."""
    request_type = "informational"
    hazard_type = "general"

    for event in tool_events:
        if event.tool_name == "classify_incident":
            try:
                result = json.loads(event.result_summary)
                hazard_type = result.get("primary_hazard", "general")
            except (json.JSONDecodeError, AttributeError):
                pass
        elif event.tool_name == "select_response_mode":
            try:
                result = json.loads(event.result_summary)
                request_type = result.get("mode", "informational")
            except (json.JSONDecodeError, AttributeError):
                pass

    tools_used = [e.tool_name for e in tool_events]
    confidence_drivers = []
    uncertainties = []

    web_searched = len(sources) > 0 or "web_search" in tools_used

    if web_searched:
        confidence_drivers.append("Web search performed for current information")
    if len(sources) > 3:
        confidence_drivers.append(f"Multiple sources checked ({len(sources)})")
    if any(s.source_name and (".gov" in s.source_name or ".org" in s.source_name) for s in sources):
        confidence_drivers.append("Official/organizational sources included")

    if len(sources) == 0:
        uncertainties.append("No external sources were checked")
    if not web_searched:
        uncertainties.append("Response based on training data only")

    return ReasoningSummary(
        request_type=request_type,
        hazard_type=hazard_type,
        location_used="Beirut, Lebanon",
        sources_checked=len(sources),
        confidence_drivers=confidence_drivers,
        uncertainties=uncertainties,
        response_mode=request_type,
    )
