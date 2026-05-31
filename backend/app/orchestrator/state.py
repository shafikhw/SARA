"""Agent state tracking for a single request."""

from __future__ import annotations
from dataclasses import dataclass, field
from app.storage.models import Source, ToolEvent, ReasoningSummary, ConfidenceScore, LatentReasoningArtifact


@dataclass
class AgentState:
    """Tracks the state of a single agent request through the orchestration pipeline."""
    
    chat_id: str = ""
    message_id: str = ""
    user_message: str = ""
    
    # Classification
    hazard_type: str = "general"
    urgency: str = "medium"
    response_mode: str = "informational"
    audience: str = "civilian"
    
    # Activity tracking
    current_step: str = ""
    completed_steps: list[str] = field(default_factory=list)
    
    # Tool results
    tool_events: list[ToolEvent] = field(default_factory=list)
    sources: list[Source] = field(default_factory=list)
    
    # Response
    response_content: str = ""
    reasoning_summary: ReasoningSummary | None = None
    confidence: ConfidenceScore | None = None
    latent_reasoning: LatentReasoningArtifact | None = None
    
    def add_tool_event(self, event: ToolEvent):
        """Record a tool execution event."""
        self.tool_events.append(event)
    
    def add_source(self, source: Source):
        """Add a source reference."""
        self.sources.append(source)
    
    def complete_step(self, step: str):
        """Mark a step as completed."""
        if step not in self.completed_steps:
            self.completed_steps.append(step)
        self.current_step = ""
