from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field


class CreateAlarmRequest(BaseModel):
    model_config = ConfigDict(
        json_schema_extra={
            "examples": [
                {"time": "07:30", "message": "Wake up"},
                {"duration": "10m", "message": "Tea"},
            ],
        },
    )

    time: str | None = Field(
        default=None,
        description="Clock time in HH:MM format. If elapsed today, it schedules for tomorrow.",
        examples=["07:30"],
    )
    duration: str | None = Field(
        default=None,
        description="Relative duration using seconds, minutes, or hours.",
        examples=["10s", "5m", "2h"],
    )
    message: str | None = Field(
        default=None,
        description="Optional alarm message. Defaults to Alarm when omitted or blank.",
        examples=["Wake up"],
    )
