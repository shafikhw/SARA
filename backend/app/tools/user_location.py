"""User location tool — fixed to Beirut, LB for demo."""

from app.tools.registry import register_tool
from app.config import settings


async def _get_user_location() -> dict:
    """Return the user's current location."""
    return {
        "city": settings.default_location_city,
        "country": settings.default_location_country,
        "country_code": settings.default_location_code,
        "coordinates": {
            "latitude": settings.default_location_lat,
            "longitude": settings.default_location_lon,
        },
        "timezone": settings.default_timezone,
        "note": "Location is currently fixed for demo purposes.",
    }


def register():
    register_tool(
        name="get_user_location",
        description=(
            "Get the user's current location including city, country, coordinates, "
            "and timezone. Use this to provide location-specific safety guidance, "
            "alerts, shelter information, and risk assessments."
        ),
        parameters={
            "type": "object",
            "properties": {},
            "required": [],
        },
        handler=_get_user_location,
    )
