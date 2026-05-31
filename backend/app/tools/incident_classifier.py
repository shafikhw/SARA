"""Incident classifier tool — categorizes the type of disaster/hazard."""

from app.tools.registry import register_tool


async def _classify_incident(user_message: str) -> dict:
    """Classify the type of incident or hazard mentioned in the user's message."""
    message_lower = user_message.lower()

    # Keyword-based classification (fast, no LLM call needed)
    classifications = []

    hazard_keywords = {
        "earthquake": ["earthquake", "quake", "seismic", "tremor", "richter"],
        "flood": ["flood", "flooding", "flash flood", "water level", "inundation"],
        "wildfire": ["wildfire", "fire", "burning", "blaze", "forest fire"],
        "storm": ["storm", "hurricane", "typhoon", "cyclone", "tornado", "wind", "lightning"],
        "armed_conflict": [
            "shelling", "bombing", "missile", "airstrike", "air strike",
            "war", "conflict", "military", "explosion", "gunfire", "combat",
            "attack", "rocket", "artillery",
        ],
        "infrastructure_outage": [
            "power outage", "blackout", "no electricity", "water supply",
            "internet down", "road closed", "bridge", "infrastructure",
        ],
        "public_health": [
            "epidemic", "pandemic", "outbreak", "disease", "contamination",
            "health emergency", "virus", "infection",
        ],
        "general_preparedness": [
            "prepare", "preparedness", "emergency kit", "evacuation plan",
            "what should i have", "before disaster", "risk", "likely",
        ],
    }

    for hazard, keywords in hazard_keywords.items():
        for keyword in keywords:
            if keyword in message_lower:
                classifications.append(hazard)
                break

    # Determine urgency
    urgency_keywords = {
        "critical": ["right now", "happening now", "immediately", "urgent", "active", "ongoing"],
        "high": ["alert", "warning", "issued", "nearby", "approaching"],
        "medium": ["expected", "forecast", "risk", "possibility"],
        "low": ["prepare", "plan", "general", "learn", "what are"],
    }

    urgency = "medium"
    for level, keywords in urgency_keywords.items():
        for keyword in keywords:
            if keyword in message_lower:
                urgency = level
                break
        if urgency != "medium":
            break

    primary = classifications[0] if classifications else "general"

    return {
        "primary_hazard": primary,
        "all_hazards": classifications if classifications else ["general"],
        "urgency": urgency,
        "message_analyzed": user_message[:100],
    }


def register():
    register_tool(
        name="classify_incident",
        description=(
            "Classify the type of disaster or hazard in the user's message. "
            "Categories: earthquake, flood, wildfire, storm, armed_conflict, "
            "infrastructure_outage, public_health, general_preparedness, general. "
            "Also determines urgency level: critical, high, medium, low."
        ),
        parameters={
            "type": "object",
            "properties": {
                "user_message": {
                    "type": "string",
                    "description": "The user's message to classify.",
                },
            },
            "required": ["user_message"],
        },
        handler=_classify_incident,
    )
