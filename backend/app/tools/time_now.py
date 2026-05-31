"""Time tool — returns current time in Beirut timezone."""

from datetime import datetime
import pytz
from app.tools.registry import register_tool
from app.config import settings


async def _get_current_time() -> dict:
    """Return current local date and time for the user's location."""
    tz = pytz.timezone(settings.default_timezone)
    now = datetime.now(tz)
    return {
        "datetime_iso": now.isoformat(),
        "date": now.strftime("%A, %B %d, %Y"),
        "time": now.strftime("%I:%M %p"),
        "timezone": settings.default_timezone,
        "utc_offset": now.strftime("%z"),
    }


def register():
    register_tool(
        name="get_current_time",
        description=(
            "Get the current local date and time for the user's location (Beirut). "
            "Use this when the user asks about 'right now', 'currently', or when "
            "time-sensitive context is needed for alerts or situational awareness."
        ),
        parameters={
            "type": "object",
            "properties": {},
            "required": [],
        },
        handler=_get_current_time,
    )
