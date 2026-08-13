"""Deterministic-enough plant model used by the mock ROS 2 node."""

from __future__ import annotations

import math
import random

from robotics_telemetry.config import (
    CRUISE_VELOCITY_MPS,
    IDLE_DRAIN_PCT_PER_S,
    RUNNING_DRAIN_PCT_PER_S,
    VELOCITY_TIME_CONSTANT_S,
)
from robotics_telemetry.telemetry import Telemetry


class RobotSim:
    """Simple unicycle-ish plant: first-order velocity, coulomb-ish battery."""

    def __init__(self) -> None:
        self.battery_pct = 100.0
        self.velocity_mps = 0.0
        self.target_velocity = 0.0
        self.running = False
        self.distance_m = 0.0
        self._phase = 0.0

    def start(self) -> None:
        if self.battery_pct <= 0.0:
            return
        self.running = True
        self.target_velocity = CRUISE_VELOCITY_MPS

    def stop(self) -> None:
        self.running = False
        self.target_velocity = 0.0

    def step(self, dt: float) -> Telemetry:
        dt = max(0.0, min(dt, 0.25))
        self._phase += dt

        # First-order lag toward the commanded speed, plus a little wander
        # while running so the live plot is not a dead-flat line.
        tau = max(VELOCITY_TIME_CONSTANT_S, 1e-3)
        alpha = 1.0 - math.exp(-dt / tau)
        self.velocity_mps += (self.target_velocity - self.velocity_mps) * alpha
        if self.running:
            wander = 0.06 * math.sin(self._phase * 1.7) + random.uniform(-0.03, 0.03)
            self.velocity_mps = max(0.0, self.velocity_mps + wander)
        else:
            self.velocity_mps = max(0.0, self.velocity_mps)

        drain = RUNNING_DRAIN_PCT_PER_S if self.running else IDLE_DRAIN_PCT_PER_S
        # Extra load proportional to speed, so stop visibly flattens the curve.
        drain += 0.12 * (self.velocity_mps / max(CRUISE_VELOCITY_MPS, 1e-3))
        self.battery_pct = max(0.0, self.battery_pct - drain * dt)

        if self.battery_pct <= 0.0:
            self.battery_pct = 0.0
            self.running = False
            self.target_velocity = 0.0
            self.velocity_mps = 0.0

        self.distance_m += self.velocity_mps * dt
        return self.snapshot()

    def snapshot(self) -> Telemetry:
        return Telemetry(
            battery_pct=round(self.battery_pct, 2),
            velocity_mps=round(self.velocity_mps, 3),
            running=self.running,
            distance_m=round(self.distance_m, 3),
        )
