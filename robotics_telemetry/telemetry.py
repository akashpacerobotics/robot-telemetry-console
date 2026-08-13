"""Wire format for the /telemetry topic.

The assignment asks for a single topic carrying battery and velocity.
A JSON payload on std_msgs/String keeps the project runnable without a
custom .msg package, while still giving a documented schema.
"""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass


@dataclass
class Telemetry:
    battery_pct: float
    velocity_mps: float
    running: bool
    distance_m: float = 0.0

    def to_json(self) -> str:
        return json.dumps(asdict(self), separators=(",", ":"))

    @classmethod
    def from_json(cls, raw: str) -> "Telemetry":
        data = json.loads(raw)
        return cls(
            battery_pct=float(data["battery_pct"]),
            velocity_mps=float(data["velocity_mps"]),
            running=bool(data["running"]),
            distance_m=float(data.get("distance_m", 0.0)),
        )
