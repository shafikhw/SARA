"""Response mode selector — determines the appropriate response style."""

from app.tools.registry import register_tool


async def _select_response_mode(user_message: str, hazard_type: str = "general", urgency: str = "medium") -> dict:
    """Select the appropriate response mode based on message context."""
    message_lower = user_message.lower()

    # Emergency mode: immediate danger
    emergency_signals = [
        "right now", "happening now", "what do i do", "help",
        "active", "ongoing", "currently", "immediately",
        "shelling", "bombing", "earthquake happening", "fire spreading",
        "trapped", "injured", "evacuate",
    ]

    # Preparedness mode: before disaster
    prep_signals = [
        "prepare", "preparedness", "before", "plan", "kit",
        "what should i have", "likely to affect", "risk",
        "prevent", "ready", "in advance", "checklist",
    ]

    # Recovery mode: after disaster
    recovery_signals = [
        "after", "recovery", "rebuild", "damage assessment",
        "insurance", "aid", "relief", "compensation",
        "return home", "cleanup", "restoration",
    ]

    # Rumor check mode
    rumor_signals = [
        "is it true", "rumor", "heard that", "circulating",
        "really", "confirm", "verify", "fact check",
        "someone said", "social media says",
    ]

    mode_scores = {
        "emergency": 0,
        "preparedness": 0,
        "recovery": 0,
        "rumor_check": 0,
        "informational": 0,
    }

    for signal in emergency_signals:
        if signal in message_lower:
            mode_scores["emergency"] += 2

    for signal in prep_signals:
        if signal in message_lower:
            mode_scores["preparedness"] += 2

    for signal in recovery_signals:
        if signal in message_lower:
            mode_scores["recovery"] += 2

    for signal in rumor_signals:
        if signal in message_lower:
            mode_scores["rumor_check"] += 2

    # Boost based on urgency
    if urgency == "critical":
        mode_scores["emergency"] += 5
    elif urgency == "high":
        mode_scores["emergency"] += 2

    # Default to informational
    mode_scores["informational"] = 1

    selected_mode = max(mode_scores, key=mode_scores.get)

    # Determine audience hints
    authority_signals = [
        "authorities", "prioritize", "operational", "resource allocation",
        "coordination", "triage", "responders", "logistics",
        "assessment", "deployment",
    ]
    is_authority = any(s in message_lower for s in authority_signals)

    return {
        "mode": selected_mode,
        "audience": "authority" if is_authority else "civilian",
        "urgency": urgency,
        "mode_description": _mode_description(selected_mode),
        "tone_guidance": _tone_guidance(selected_mode, is_authority),
    }


def _mode_description(mode: str) -> str:
    return {
        "emergency": "Active emergency — prioritize immediate safety actions",
        "preparedness": "Pre-disaster preparation — provide planning guidance",
        "recovery": "Post-disaster recovery — focus on aid, rebuilding, and services",
        "rumor_check": "Information verification — compare claims against sources",
        "informational": "General information request — provide balanced context",
    }.get(mode, "General inquiry")


def _tone_guidance(mode: str, is_authority: bool) -> str:
    if mode == "emergency":
        if is_authority:
            return "Direct, structured, operational. Lead with critical actions and resource status."
        return "Calm, clear, concise. Lead with immediate protective actions. Avoid alarming language."

    if mode == "preparedness":
        if is_authority:
            return "Analytical, systematic. Include risk factors and planning frameworks."
        return "Encouraging, actionable. Break down steps clearly. Use checklists."

    if mode == "recovery":
        if is_authority:
            return "Structured assessment format. Include priorities and resource needs."
        return "Supportive, practical. Focus on available services and next steps."

    if is_authority:
        return "Structured, analytical. Include data points and operational recommendations."
    return "Clear, helpful. Prioritize actionable information."


def register():
    register_tool(
        name="select_response_mode",
        description=(
            "Determine the appropriate response mode for the assistant: "
            "emergency (active crisis), preparedness (before disaster), "
            "recovery (after disaster), rumor_check (claim verification), "
            "or informational (general). Also detects whether the user "
            "is a civilian or authority figure."
        ),
        parameters={
            "type": "object",
            "properties": {
                "user_message": {
                    "type": "string",
                    "description": "The user's message to analyze.",
                },
                "hazard_type": {
                    "type": "string",
                    "description": "Detected hazard type if known.",
                },
                "urgency": {
                    "type": "string",
                    "enum": ["critical", "high", "medium", "low"],
                    "description": "Detected urgency level if known.",
                },
            },
            "required": ["user_message"],
        },
        handler=_select_response_mode,
    )
