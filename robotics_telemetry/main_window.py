"""Main UI thread: controls, status, plot, and CSV preview."""

from __future__ import annotations

import time
from pathlib import Path

from PyQt5.QtCore import Qt, QTimer
from PyQt5.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QPushButton,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)

from robotics_telemetry.config import (
    CMD_START_TOPIC,
    CMD_STOP_TOPIC,
    CONNECTION_TIMEOUT_S,
    LOW_BATTERY_PCT,
    TELEMETRY_TOPIC,
)
from robotics_telemetry.csv_logger import CsvLogger
from robotics_telemetry.plot_widget import TelemetryPlot
from robotics_telemetry.ros_worker import RosWorker
from robotics_telemetry.telemetry import Telemetry
from robotics_telemetry.widgets import BatteryCard, ConnectionBadge, LogPreview, MetricCard


class MainWindow(QMainWindow):
    def __init__(self, worker: RosWorker, logger: CsvLogger) -> None:
        super().__init__()
        self._worker = worker
        self._logger = logger
        self._last_rx: float | None = None
        self._connected = False
        self._t0 = time.monotonic()
        self._robot_running = False

        self.setWindowTitle("Robot Telemetry Console")
        self.resize(1180, 740)
        self.setMinimumSize(980, 640)

        self._build()
        self._wire()

        self._watchdog = QTimer(self)
        self._watchdog.timeout.connect(self._check_connection)
        self._watchdog.start(200)

    def _build(self) -> None:
        root = QWidget()
        self.setCentralWidget(root)
        page = QVBoxLayout(root)
        page.setContentsMargins(16, 14, 16, 12)
        page.setSpacing(12)

        page.addLayout(self._header())

        body = QHBoxLayout()
        body.setSpacing(12)
        body.addWidget(self._rail(), 0)
        body.addWidget(self._plot_panel(), 1)
        page.addLayout(body, 1)

        footer = QLabel(
            f"{TELEMETRY_TOPIC}   {CMD_START_TOPIC}   {CMD_STOP_TOPIC}"
            "    ·    Ubuntu 22.04    ·    ROS 2 Humble    ·    PyQt5"
        )
        footer.setObjectName("footer")
        page.addWidget(footer)

    def _header(self) -> QHBoxLayout:
        row = QHBoxLayout()
        title_col = QVBoxLayout()
        title_col.setSpacing(2)
        title = QLabel("ROBOT TELEMETRY CONSOLE")
        title.setObjectName("title")
        sub = QLabel("MOCK UNIT-01   ·   SIMULATED /telemetry STREAM")
        sub.setObjectName("subtitle")
        title_col.addWidget(title)
        title_col.addWidget(sub)

        self._badge = ConnectionBadge()
        self._badge.set_state(False, "WAITING FOR MOCK NODE")

        row.addLayout(title_col, 1)
        row.addWidget(self._badge, 0, Qt.AlignRight | Qt.AlignVCenter)
        return row

    def _rail(self) -> QFrame:
        rail = QFrame()
        rail.setObjectName("rail")
        rail.setFixedWidth(292)
        col = QVBoxLayout(rail)
        col.setContentsMargins(16, 16, 16, 16)
        col.setSpacing(10)

        col.addWidget(self._section("CONTROLS"))
        self._start = QPushButton("START")
        self._start.setObjectName("startBtn")
        self._stop = QPushButton("STOP")
        self._stop.setObjectName("stopBtn")
        self._stop.setEnabled(False)
        col.addWidget(self._start)
        col.addWidget(self._stop)

        col.addSpacing(8)
        col.addWidget(self._section("LINK"))
        self._link_detail = QLabel("ROS bridge starting…")
        self._link_detail.setObjectName("subtitle")
        self._link_detail.setWordWrap(True)
        col.addWidget(self._link_detail)

        col.addSpacing(6)
        col.addWidget(self._section("LOGGER"))
        self._log_path = QLabel(str(self._logger.path))
        self._log_path.setObjectName("subtitle")
        self._log_path.setWordWrap(True)
        self._log_count = QLabel("0 samples written")
        self._log_count.setObjectName("subtitle")
        col.addWidget(self._log_path)
        col.addWidget(self._log_count)

        col.addSpacing(6)
        col.addWidget(self._section("CSV TAIL"))
        self._preview = LogPreview()
        col.addWidget(self._preview, 1)
        return rail

    def _plot_panel(self) -> QFrame:
        frame = QFrame()
        frame.setObjectName("plotFrame")
        col = QVBoxLayout(frame)
        col.setContentsMargins(12, 12, 12, 12)
        col.setSpacing(10)

        metrics = QHBoxLayout()
        metrics.setSpacing(10)
        self._batt_card = BatteryCard()
        self._vel_card = MetricCard("VELOCITY", "m/s")
        self._state_card = MetricCard("STATE", "plant")
        self._dist_card = MetricCard("DISTANCE", "m")
        for card in (self._batt_card, self._vel_card, self._state_card, self._dist_card):
            card.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
            card.setFixedHeight(118)
            metrics.addWidget(card)
        col.addLayout(metrics)

        self._plot = TelemetryPlot()
        col.addWidget(self._plot, 1)
        return frame

    def _section(self, text: str) -> QLabel:
        label = QLabel(text)
        label.setObjectName("section")
        return label

    def _wire(self) -> None:
        self._start.clicked.connect(self._on_start)
        self._stop.clicked.connect(self._on_stop)
        self._worker.telemetry.connect(self._on_telemetry)
        self._worker.status.connect(self._on_worker_status)
        self._worker.failed.connect(self._on_worker_failed)

    def _on_start(self) -> None:
        self._worker.request_start()
        self._start.setEnabled(False)
        self._stop.setEnabled(True)

    def _on_stop(self) -> None:
        self._worker.request_stop()
        self._start.setEnabled(True)
        self._stop.setEnabled(False)

    def _on_telemetry(self, sample: Telemetry) -> None:
        now = time.monotonic()
        self._last_rx = now
        if not self._connected:
            self._connected = True
            self._badge.set_state(True, "CONNECTED  ·  10 Hz")

        self._robot_running = sample.running
        self._batt_card.set_battery(sample.battery_pct)
        self._vel_card.set_value(f"{sample.velocity_mps:.2f}", "#f5b942")
        self._dist_card.set_value(f"{sample.distance_m:.1f}", "#5b9dff")

        if sample.battery_pct <= 0:
            state, color = "DEAD", "#ff6b5a"
        elif sample.battery_pct <= LOW_BATTERY_PCT and sample.running:
            state, color = "LOW BATT", "#f5b942"
        elif sample.running:
            state, color = "RUNNING", "#4ade80"
        else:
            state, color = "IDLE", "#7d8b9a"
        self._state_card.set_value(state, color)

        self._plot.append(now, sample.battery_pct, sample.velocity_mps)
        self._logger.write(sample, now)
        elapsed = now - self._t0
        self._preview.append_row(
            elapsed, sample.battery_pct, sample.velocity_mps, sample.running
        )
        self._log_count.setText(f"{self._logger.rows_written} samples written")

        age_ms = 0
        self._link_detail.setText(
            f"Receiving {TELEMETRY_TOPIC}\nlast sample {age_ms} ms ago"
        )

    def _check_connection(self) -> None:
        if self._last_rx is None:
            return
        age = time.monotonic() - self._last_rx
        if self._connected and age > CONNECTION_TIMEOUT_S:
            self._connected = False
            self._badge.set_state(False, "LINK LOST  ·  NO TELEMETRY")
            self._link_detail.setText("Waiting for /telemetry…")
            self._state_card.set_value("OFFLINE", "#f5b942")
        elif self._connected:
            self._link_detail.setText(
                f"Receiving {TELEMETRY_TOPIC}\nlast sample {int(age * 1000)} ms ago"
            )

    def _on_worker_status(self, text: str) -> None:
        if self._last_rx is None:
            self._link_detail.setText(text + "\nWaiting for /telemetry…")

    def _on_worker_failed(self, text: str) -> None:
        self._badge.set_state(False, "ROS FAILED")
        self._link_detail.setText(text)

    def closeEvent(self, event) -> None:
        self._watchdog.stop()
        self._worker.shutdown()
        self._worker.wait(2000)
        self._logger.close()
        event.accept()

    def log_path(self) -> Path:
        return self._logger.path
