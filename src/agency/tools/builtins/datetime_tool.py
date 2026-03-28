"""Datetime tool — return current date/time information.

Simple but useful: agents often need to know the current date for
tasks involving scheduling, deadlines, or time-sensitive reasoning.
"""

from datetime import datetime, timezone

from pydantic import BaseModel, Field

from agency.tools.definition import ToolDefinition


class DatetimeInput(BaseModel):
    timezone_name: str = Field(
        default="UTC",
        description="Timezone name, e.g. 'UTC', 'US/Eastern', 'Europe/London'.",
    )


async def _get_datetime(inp: DatetimeInput) -> str:
    try:
        if inp.timezone_name.upper() == "UTC":
            now = datetime.now(timezone.utc)
        else:
            # zoneinfo is stdlib in Python 3.9+
            from zoneinfo import ZoneInfo

            now = datetime.now(ZoneInfo(inp.timezone_name))
        return now.strftime("%Y-%m-%d %H:%M:%S %Z")
    except Exception as exc:
        return f"Error getting datetime: {exc}"


datetime_tool = ToolDefinition(
    name="get_current_datetime",
    description="Return the current date and time in the specified timezone (default UTC).",
    input_model=DatetimeInput,
    handler=_get_datetime,
)
