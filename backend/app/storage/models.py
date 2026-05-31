"""Pydantic models for data structures used throughout the app."""

from __future__ import annotations
from typing import Optional
from pydantic import BaseModel, Field


class Source(BaseModel):
    """A source reference from web search."""
    title: str = ""
    url: str = ""
    snippet: str = ""
    source_name: str = ""
    published_date: str = ""
    credibility: str = "unknown"  # official, humanitarian, news, social, unknown
    relevance_score: float = 0.0


class ToolEvent(BaseModel):
    """Record of a tool invocation."""
    tool_name: str
    arguments: dict = Field(default_factory=dict)
    result_summary: str = ""
    timestamp: str = ""
    duration_ms: int = 0


class ReasoningSummary(BaseModel):
    """Structured rationale for an answer — safe, user-facing."""
    request_type: str = ""  # preparedness, emergency, recovery, informational, rumor_check
    hazard_type: str = ""
    location_used: str = ""
    sources_checked: int = 0
    confidence_drivers: list[str] = Field(default_factory=list)
    uncertainties: list[str] = Field(default_factory=list)
    response_mode: str = ""


class ConfidenceScore(BaseModel):
    """Model-generated confidence assessment."""
    score: int = Field(default=50, ge=0, le=100)
    reason: str = ""


# === Latent Discovery Models ===

class LatentNode(BaseModel):
    """A node in the latent reasoning graph."""
    id: str = ""
    name: str = ""
    description: str = ""
    relevance_score: float = Field(default=0.5, ge=0.0, le=1.0)
    node_type: str = "latent"  # observed_input | latent | output | confidence_driver


class LatentEdge(BaseModel):
    """A directed edge in the latent reasoning graph."""
    source: str = ""
    target: str = ""
    explanation: str = ""
    influence_level: str = "medium"  # low | medium | high


class BayesianResult(BaseModel):
    """Result of Bayesian inference over the latent graph."""
    posterior_confidence: float = Field(default=0.5, ge=0.0, le=1.0)
    posterior_confidence_pct: int = Field(default=50, ge=0, le=100)
    latent_posteriors: dict[str, float] = Field(default_factory=dict)
    contributions: dict[str, float] = Field(default_factory=dict)
    x_direct_contribution: float = Field(default=0.5, ge=0.0, le=1.0)
    computation_log: list[str] = Field(default_factory=list)


class LatentReasoningArtifact(BaseModel):
    """Full structured latent reasoning artifact for a response."""
    query_summary: str = ""
    max_latent_variables: int = 4
    observed_input: Optional[LatentNode] = None  # Single aggregated X
    latent_nodes: list[LatentNode] = Field(default_factory=list)
    output_node: Optional[LatentNode] = None
    confidence_node: Optional[LatentNode] = None
    edges: list[LatentEdge] = Field(default_factory=list)
    summary: str = ""
    uncertainty_notes: list[str] = Field(default_factory=list)
    confidence_driver_summary: str = ""
    bayesian_result: Optional[BayesianResult] = None


class Message(BaseModel):
    """A single chat message."""
    id: str = ""
    chat_id: str = ""
    role: str = ""  # user, assistant, system
    content: str = ""
    timestamp: str = ""
    confidence: Optional[ConfidenceScore] = None
    sources: list[Source] = Field(default_factory=list)
    tool_events: list[ToolEvent] = Field(default_factory=list)
    reasoning_summary: Optional[ReasoningSummary] = None
    latent_reasoning: Optional[LatentReasoningArtifact] = None
    response_mode: str = ""
    hazard_type: str = ""


class ChatSummary(BaseModel):
    """Summary of a chat for listing."""
    id: str
    title: str
    created_at: str
    updated_at: str
    message_count: int = 0


class ChatDetail(BaseModel):
    """Full chat with messages."""
    id: str
    title: str
    created_at: str
    updated_at: str
    messages: list[Message] = Field(default_factory=list)


class ChatRequest(BaseModel):
    """Incoming chat request from frontend."""
    chat_id: str
    message: str
    max_latent_variables: int = Field(default=4, ge=1, le=8)
