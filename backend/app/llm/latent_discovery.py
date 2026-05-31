"""Latent discovery module — discovers disaster-specific latent variables and dependencies.

Streams raw chain-of-thought tokens during discovery, then emits the structured artifact.
Uses a single aggregated X node for all observed evidence and computes Bayesian confidence.
"""

from __future__ import annotations
import json
import asyncio
from datetime import datetime, timezone
from typing import AsyncGenerator
from openai import AsyncOpenAI
from app.config import settings
from app.llm.prompts import LATENT_DISCOVERY_PROMPT
from app.llm.bayesian_inference import compute_bayesian_confidence
from app.storage.models import (
    LatentNode, LatentEdge, LatentReasoningArtifact,
    ToolEvent, Source,
)

client = AsyncOpenAI(api_key=settings.openai_api_key)


# ─────────────────────────────────────────────────────────────────
# Evidence Bundle — builds a single aggregated X node
# ─────────────────────────────────────────────────────────────────

def build_evidence_bundle(
    user_message: str,
    messages: list[dict],
    tool_events: list[ToolEvent],
    sources: list[Source],
    hazard_type: str = "general",
    response_mode: str = "informational",
    location: str = "Beirut, Lebanon",
    current_time: str = "",
) -> tuple[str, LatentNode]:
    """
    Build a structured evidence bundle text AND a single aggregated X node.

    Returns:
        (evidence_text, x_node)
    """
    parts = []
    x_components: list[str] = []

    # ── User Query ──
    parts.append(f"### User Query\n{user_message}")
    x_components.append(f"User query: \"{user_message[:150]}\"")

    # ── User Location ──
    actual_location = location
    for te in tool_events:
        if te.tool_name == "get_user_location" and te.result_summary:
            try:
                loc_data = json.loads(te.result_summary)
                city = loc_data.get("city", "")
                country = loc_data.get("country", "")
                if city:
                    actual_location = f"{city}, {country}"
            except (json.JSONDecodeError, AttributeError):
                pass
    parts.append(f"\n### User Location\n{actual_location}")
    x_components.append(f"Location: {actual_location}")

    # ── Current Time ──
    time_str = current_time or datetime.now(timezone.utc).isoformat()
    for te in tool_events:
        if te.tool_name == "get_current_time" and te.result_summary:
            try:
                time_data = json.loads(te.result_summary)
                time_str = time_data.get("local_time", time_str)
            except (json.JSONDecodeError, AttributeError):
                pass
    parts.append(f"\n### Current Time\n{time_str}")
    x_components.append(f"Time: {time_str}")

    # ── Hazard Classification ──
    actual_hazard = hazard_type
    for te in tool_events:
        if te.tool_name == "classify_incident" and te.result_summary:
            try:
                hazard_data = json.loads(te.result_summary)
                actual_hazard = hazard_data.get("primary_hazard", hazard_type)
            except (json.JSONDecodeError, AttributeError):
                pass
    parts.append(f"\n### Detected Hazard Type\n{actual_hazard}")
    if actual_hazard != "general":
        x_components.append(f"Hazard: {actual_hazard}")

    # ── Response Mode ──
    actual_mode = response_mode
    for te in tool_events:
        if te.tool_name == "select_response_mode" and te.result_summary:
            try:
                mode_data = json.loads(te.result_summary)
                actual_mode = mode_data.get("mode", response_mode)
            except (json.JSONDecodeError, AttributeError):
                pass
    parts.append(f"\n### Response Mode\n{actual_mode}")
    x_components.append(f"Mode: {actual_mode}")

    # ── Tool Outputs ──
    if tool_events:
        tool_lines = []
        for te in tool_events:
            summary = te.result_summary[:300] if te.result_summary else "No result"
            tool_lines.append(f"  - **{te.tool_name}**: {summary}")
        parts.append(f"\n### Tool Outputs ({len(tool_events)} tools called)\n" + "\n".join(tool_lines))
        x_components.append(f"{len(tool_events)} tool outputs")

    # ── Web Search Results ──
    if sources:
        source_lines = []
        for s in sources[:8]:
            snippet = s.snippet[:120] if s.snippet else ""
            source_lines.append(f"  - [{s.source_name}] **{s.title}**: {snippet}")
        parts.append(f"\n### Web Search Sources ({len(sources)} found)\n" + "\n".join(source_lines))
        x_components.append(f"{len(sources)} web sources")
    else:
        parts.append("\n### Web Search Sources\nNo web sources retrieved")

    # ── Recent Chat Context ──
    recent = messages[-6:] if len(messages) > 6 else messages
    if len(recent) > 1:
        context_lines = []
        for m in recent[:-1]:
            role = m.get("role", "unknown")
            content = m.get("content", "")[:150]
            context_lines.append(f"  [{role}]: {content}")
        if context_lines:
            parts.append(f"\n### Recent Chat Context ({len(context_lines)} messages)\n" + "\n".join(context_lines))
            x_components.append(f"{len(context_lines)} prior messages")

    # Build the single aggregated X node
    x_node = LatentNode(
        id="x_evidence",
        name="Observed Evidence (X)",
        description="Aggregated evidence: " + "; ".join(x_components),
        relevance_score=1.0,
        node_type="observed_input",
    )

    return "\n".join(parts), x_node


# ─────────────────────────────────────────────────────────────────
# Build latent summary for injection into response generation
# ─────────────────────────────────────────────────────────────────

def build_latent_summary(artifact: LatentReasoningArtifact) -> str:
    """Convert a latent artifact into a text summary for injection into the response prompt."""
    lines = []
    lines.append(f"Query: {artifact.query_summary}")
    lines.append("")

    if artifact.latent_nodes:
        lines.append("Discovered Latent Variables:")
        for node in artifact.latent_nodes:
            lines.append(
                f"  - {node.name} (P(Z|X)={node.relevance_score:.0%}): {node.description}"
            )
        lines.append("")

    if artifact.edges:
        lines.append("Key Dependencies:")
        for edge in artifact.edges:
            lines.append(
                f"  - {edge.source} → {edge.target} ({edge.influence_level}): {edge.explanation}"
            )
        lines.append("")

    if artifact.uncertainty_notes:
        lines.append("Identified Uncertainties:")
        for note in artifact.uncertainty_notes:
            lines.append(f"  - {note}")
        lines.append("")

    if artifact.bayesian_result:
        br = artifact.bayesian_result
        lines.append(f"Bayesian Confidence: P(Y|Z,X) = {br.posterior_confidence_pct}%")
        if br.computation_log:
            for entry in br.computation_log[-3:]:
                lines.append(f"  • {entry}")

    if artifact.confidence_driver_summary:
        lines.append(f"\nConfidence Drivers: {artifact.confidence_driver_summary}")

    return "\n".join(lines)


# ─────────────────────────────────────────────────────────────────
# Run latent discovery with CoT streaming + Bayesian inference
# ─────────────────────────────────────────────────────────────────

async def run_latent_discovery(
    evidence_bundle: str,
    x_node: LatentNode,
    max_latent_vars: int = 4,
    cancel_event: asyncio.Event | None = None,
) -> AsyncGenerator[dict, None]:
    """
    Run latent variable discovery with raw chain-of-thought streaming.

    Yields:
      {"type": "latent_cot", "content": "..."}
      {"type": "latent_progress", "status": "...", "step": "..."}
      {"type": "latent_artifact", "data": {...}}
    """
    max_latent_vars = max(1, min(8, max_latent_vars))

    prompt = LATENT_DISCOVERY_PROMPT.format(
        evidence_bundle=evidence_bundle,
        max_latent_variables=max_latent_vars,
    )

    yield {
        "type": "latent_progress",
        "status": "Analyzing query and evidence",
        "step": "analyze",
    }

    try:
        accumulated = ""

        # Stream the response — yield raw tokens as CoT
        stream = client.responses.stream(
            model="gpt-4o-mini",
            input=prompt,
            temperature=0.4,
        )

        async with stream as s:
            async for event in s:
                if cancel_event and cancel_event.is_set():
                    return

                if event.type == "response.output_text.delta":
                    accumulated += event.delta
                    yield {"type": "latent_cot", "content": event.delta}

        yield {
            "type": "latent_progress",
            "status": "Building dependency graph",
            "step": "graph",
        }

        # Parse the JSON from accumulated text
        artifact = _parse_latent_response(accumulated, max_latent_vars)

        # Set the single aggregated X node
        artifact.observed_input = x_node

        # Validate graph completeness — ensure no isolated nodes
        _ensure_complete_graph(artifact)

        yield {
            "type": "latent_progress",
            "status": "Computing Bayesian confidence",
            "step": "bayesian",
        }

        # Run Bayesian inference
        bayesian_result = compute_bayesian_confidence(artifact)
        artifact.bayesian_result = bayesian_result

        await asyncio.sleep(0.15)

        yield {
            "type": "latent_artifact",
            "data": artifact.model_dump(),
        }

    except Exception as e:
        fallback = LatentReasoningArtifact(
            query_summary="Latent discovery encountered an error",
            max_latent_variables=max_latent_vars,
            observed_input=x_node,
            summary=f"Error during latent discovery: {str(e)[:200]}",
            uncertainty_notes=["Latent discovery could not complete"],
        )
        yield {
            "type": "latent_artifact",
            "data": fallback.model_dump(),
        }


# ─────────────────────────────────────────────────────────────────
# Graph completeness enforcement
# ─────────────────────────────────────────────────────────────────

def _ensure_complete_graph(artifact: LatentReasoningArtifact):
    """Ensure every Zi has X→Zi and Zi→Y edges. Add missing ones."""
    x_id = artifact.observed_input.id if artifact.observed_input else "x_evidence"
    y_id = artifact.output_node.id if artifact.output_node else "y_response"

    existing_edges = {(e.source, e.target) for e in artifact.edges}
    z_ids = {n.id for n in artifact.latent_nodes}

    for z_id in z_ids:
        # Ensure X → Zi
        if (x_id, z_id) not in existing_edges:
            artifact.edges.append(LatentEdge(
                source=x_id,
                target=z_id,
                explanation="Evidence informs this latent factor",
                influence_level="medium",
            ))
        # Ensure Zi → Y
        if (z_id, y_id) not in existing_edges:
            artifact.edges.append(LatentEdge(
                source=z_id,
                target=y_id,
                explanation="This latent factor affects response quality",
                influence_level="medium",
            ))

    # Ensure X → Y
    if (x_id, y_id) not in existing_edges:
        artifact.edges.append(LatentEdge(
            source=x_id,
            target=y_id,
            explanation="Direct evidence influence on the response",
            influence_level="medium",
        ))


# ─────────────────────────────────────────────────────────────────
# JSON parser
# ─────────────────────────────────────────────────────────────────

def _parse_latent_response(raw: str, max_vars: int) -> LatentReasoningArtifact:
    """Parse the LLM JSON response into a validated LatentReasoningArtifact."""
    text = raw.strip()

    # Remove markdown fences if present
    if text.startswith("```"):
        lines = text.split("\n")
        if lines[0].startswith("```"):
            lines = lines[1:]
        if lines and lines[-1].strip() == "```":
            lines = lines[:-1]
        text = "\n".join(lines)

    try:
        data = json.loads(text)
    except json.JSONDecodeError:
        start = text.find("{")
        end = text.rfind("}") + 1
        if start >= 0 and end > start:
            try:
                data = json.loads(text[start:end])
            except json.JSONDecodeError:
                return LatentReasoningArtifact(
                    query_summary="Could not parse latent discovery output",
                    max_latent_variables=max_vars,
                    summary="The latent discovery model returned invalid JSON",
                    uncertainty_notes=["Parsing failed — raw output was not valid JSON"],
                )
        else:
            return LatentReasoningArtifact(
                query_summary="Could not parse latent discovery output",
                max_latent_variables=max_vars,
                summary="The latent discovery model returned no parseable JSON",
                uncertainty_notes=["No JSON found in model output"],
            )

    latent = [LatentNode(**n) for n in data.get("latent_nodes", [])]
    latent = latent[:max_vars]

    for node in latent:
        node.relevance_score = max(0.0, min(1.0, node.relevance_score))

    edges = [LatentEdge(**e) for e in data.get("edges", [])]
    valid_levels = {"low", "medium", "high"}
    for edge in edges:
        if edge.influence_level not in valid_levels:
            edge.influence_level = "medium"

    output_node = None
    if data.get("output_node"):
        output_node = LatentNode(**data["output_node"])

    confidence_node = None
    if data.get("confidence_node"):
        confidence_node = LatentNode(**data["confidence_node"])

    return LatentReasoningArtifact(
        query_summary=data.get("query_summary", ""),
        max_latent_variables=max_vars,
        latent_nodes=latent,
        output_node=output_node,
        confidence_node=confidence_node,
        edges=edges,
        summary=data.get("summary", ""),
        uncertainty_notes=data.get("uncertainty_notes", []),
        confidence_driver_summary=data.get("confidence_driver_summary", ""),
    )
