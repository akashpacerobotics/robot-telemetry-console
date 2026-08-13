"""Append-only telemetry log. Written only from the Qt UI thread."""

from __future__ import annotations

import csv
from datetime import datetime, timezone
from pathlib import Path

from robotics_telemetry.config import CSV_DIRNAME
from robotics_telemetry.telemetry import Telemetry


class CsvLogger:
    HEADER = (
        "timestamp_iso",
        "elapsed_s",
        "battery_pct",
        "velocity_mps",
        "running",
        "distance_m",
    )

    def __init__(self, directory: Path | None = None) -> None:
        root = Path(directory) if directory is not None else Path.cwd() / CSV_DIRNAME
        root.mkdir(parents=True, exist_ok=True)
        stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        self.path = root / f"telemetry_{stamp}.csv"
        self._file = self.path.open("w", newline="", encoding="utf-8")
        self._writer = csv.writer(self._file)
        self._writer.writerow(self.HEADER)
        self._file.flush()
        self.rows_written = 0
        self._t0: float | None = None

    def write(self, sample: Telemetry, monotonic_s: float) -> None:
        if self._t0 is None:
            self._t0 = monotonic_s
        elapsed = monotonic_s - self._t0
        iso = datetime.now(timezone.utc).isoformat(timespec="milliseconds")
        self._writer.writerow(
            [
                iso,
                f"{elapsed:.3f}",
                f"{sample.battery_pct:.2f}",
                f"{sample.velocity_mps:.3f}",
                int(sample.running),
                f"{sample.distance_m:.3f}",
            ]
        )
        self.rows_written += 1
        if self.rows_written % 5 == 0:
            self._file.flush()

    def close(self) -> None:
        if not self._file.closed:
            self._file.flush()
            self._file.close()
