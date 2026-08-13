"""Live rolling plots for battery and velocity."""

from __future__ import annotations

from collections import deque

import pyqtgraph as pg
from PyQt5.QtWidgets import QVBoxLayout, QWidget

from robotics_telemetry.config import PLOT_WINDOW_S

pg.setConfigOptions(antialias=True, background="#0b0f14", foreground="#7d8b9a")


def _style_plot(plot: pg.PlotWidget, title: str, y_label: str, y_range) -> None:
    plot.setTitle(title, color="#7d8b9a", size="10pt")
    plot.setLabel("left", y_label, color="#7d8b9a")
    plot.setLabel("bottom", "time (s)", color="#7d8b9a")
    plot.showGrid(x=True, y=True, alpha=0.25)
    plot.setMouseEnabled(x=False, y=False)
    plot.hideButtons()
    plot.setMenuEnabled(False)
    plot.setYRange(*y_range, padding=0.02)
    plot.getAxis("left").setTextPen("#7d8b9a")
    plot.getAxis("bottom").setTextPen("#7d8b9a")
    plot.getPlotItem().layout.setContentsMargins(10, 10, 28, 12)


class TelemetryPlot(QWidget):
    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self._t0: float | None = None
        self._times: deque[float] = deque()
        self._batt: deque[float] = deque()
        self._vel: deque[float] = deque()

        self._batt_plot = pg.PlotWidget()
        self._vel_plot = pg.PlotWidget()
        _style_plot(self._batt_plot, "BATTERY", "%", (0, 100))
        _style_plot(self._vel_plot, "VELOCITY", "m/s", (0, 2.4))

        self._batt_curve = self._batt_plot.plot(
            pen=pg.mkPen("#2ee6d6", width=2), name="battery"
        )
        self._vel_curve = self._vel_plot.plot(
            pen=pg.mkPen("#f5b942", width=2), name="velocity"
        )

        layout = QVBoxLayout(self)
        layout.setContentsMargins(8, 8, 8, 8)
        layout.setSpacing(8)
        layout.addWidget(self._batt_plot, 1)
        layout.addWidget(self._vel_plot, 1)

    def append(self, monotonic_s: float, battery: float, velocity: float) -> None:
        if self._t0 is None:
            self._t0 = monotonic_s
        t = monotonic_s - self._t0
        self._times.append(t)
        self._batt.append(battery)
        self._vel.append(velocity)

        cutoff = t - PLOT_WINDOW_S
        while self._times and self._times[0] < cutoff:
            self._times.popleft()
            self._batt.popleft()
            self._vel.popleft()

        xs = list(self._times)
        self._batt_curve.setData(xs, list(self._batt))
        self._vel_curve.setData(xs, list(self._vel))
        if xs:
            left = max(0.0, xs[-1] - PLOT_WINDOW_S)
            right = left + PLOT_WINDOW_S
            self._batt_plot.setXRange(left, right, padding=0.04)
            self._vel_plot.setXRange(left, right, padding=0.04)
