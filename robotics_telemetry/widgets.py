"""Small reusable dashboard widgets."""

from __future__ import annotations

from PyQt5.QtCore import QSize, Qt
from PyQt5.QtGui import QColor, QPainter, QPen, QRadialGradient
from PyQt5.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QProgressBar,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)


class Led(QWidget):
    """Round status lamp. Color is set from the outside."""

    def __init__(self, diameter: int = 12, parent=None) -> None:
        super().__init__(parent)
        self._color = QColor("#5c6b7a")
        self._diameter = diameter
        self.setFixedSize(diameter + 8, diameter + 8)

    def set_color(self, hex_color: str) -> None:
        self._color = QColor(hex_color)
        self.update()

    def paintEvent(self, _event) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        cx = self.width() / 2
        cy = self.height() / 2
        r = self._diameter / 2
        glow = QRadialGradient(cx, cy, r * 1.8)
        glow.setColorAt(0.0, QColor(self._color.red(), self._color.green(), self._color.blue(), 160))
        glow.setColorAt(1.0, QColor(self._color.red(), self._color.green(), self._color.blue(), 0))
        painter.setPen(Qt.NoPen)
        painter.setBrush(glow)
        painter.drawEllipse(int(cx - r * 1.6), int(cy - r * 1.6), int(r * 3.2), int(r * 3.2))
        painter.setBrush(self._color)
        painter.setPen(QPen(self._color.lighter(140), 1))
        painter.drawEllipse(int(cx - r), int(cy - r), self._diameter, self._diameter)


class MetricCard(QFrame):
    def __init__(self, label: str, unit: str, parent=None) -> None:
        super().__init__(parent)
        self.setObjectName("metricCard")
        layout = QVBoxLayout(self)
        layout.setContentsMargins(14, 12, 14, 12)
        layout.setSpacing(2)

        self._label = QLabel(label.upper())
        self._label.setObjectName("metricLabel")
        self._value = QLabel("—")
        self._value.setObjectName("metricValue")
        self._unit = QLabel(unit)
        self._unit.setObjectName("metricUnit")

        layout.addWidget(self._label)
        layout.addWidget(self._value)
        layout.addWidget(self._unit)
        layout.addStretch(1)

    def set_value(self, text: str, color: str | None = None) -> None:
        self._value.setText(text)
        if color:
            self._value.setStyleSheet(f"color: {color};")
        else:
            self._value.setStyleSheet("")


class BatteryCard(QFrame):
    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.setObjectName("metricCard")
        layout = QVBoxLayout(self)
        layout.setContentsMargins(14, 12, 14, 12)
        layout.setSpacing(6)

        title = QLabel("BATTERY")
        title.setObjectName("metricLabel")
        self._value = QLabel("—")
        self._value.setObjectName("metricValue")
        self._bar = QProgressBar()
        self._bar.setRange(0, 1000)
        self._bar.setTextVisible(False)
        self._bar.setValue(0)

        layout.addWidget(title)
        layout.addWidget(self._value)
        layout.addWidget(self._bar)
        layout.addStretch(1)

    def set_battery(self, pct: float) -> None:
        self._value.setText(f"{pct:.1f}")
        self._bar.setValue(int(pct * 10))
        if pct <= 10:
            self._bar.setObjectName("batteryCritical")
            color = "#ff6b5a"
        elif pct <= 20:
            self._bar.setObjectName("batteryLow")
            color = "#f5b942"
        else:
            self._bar.setObjectName("")
            color = "#2ee6d6"
        self._value.setStyleSheet(f"color: {color};")
        # Force style re-apply after objectName change.
        self._bar.style().unpolish(self._bar)
        self._bar.style().polish(self._bar)


class ConnectionBadge(QWidget):
    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        row = QHBoxLayout(self)
        row.setContentsMargins(0, 0, 0, 0)
        row.setSpacing(8)
        self._led = Led(11)
        self._text = QLabel("WAITING")
        self._text.setObjectName("subtitle")
        row.addWidget(self._led)
        row.addWidget(self._text)

    def set_state(self, connected: bool, detail: str) -> None:
        if connected:
            self._led.set_color("#4ade80")
            self._text.setText(detail)
            self._text.setStyleSheet("color: #4ade80; letter-spacing: 0.8px; font-size: 11px;")
        else:
            self._led.set_color("#f5b942")
            self._text.setText(detail)
            self._text.setStyleSheet("color: #f5b942; letter-spacing: 0.8px; font-size: 11px;")


class LogPreview(QTableWidget):
    COLUMNS = ("t (s)", "batt %", "vel m/s", "run")

    def __init__(self, parent=None) -> None:
        super().__init__(0, len(self.COLUMNS), parent)
        self.setHorizontalHeaderLabels(self.COLUMNS)
        self.verticalHeader().setVisible(False)
        self.setEditTriggers(QTableWidget.NoEditTriggers)
        self.setSelectionMode(QTableWidget.NoSelection)
        self.setAlternatingRowColors(True)
        self.setFocusPolicy(Qt.NoFocus)
        self.setShowGrid(False)
        header = self.horizontalHeader()
        header.setSectionResizeMode(QHeaderView.Stretch)
        self.verticalHeader().setDefaultSectionSize(22)
        self.setMinimumHeight(160)

    def sizeHint(self) -> QSize:
        return QSize(260, 180)

    def append_row(self, elapsed: float, battery: float, velocity: float, running: bool) -> None:
        row = self.rowCount()
        self.insertRow(row)
        values = (
            f"{elapsed:.2f}",
            f"{battery:.1f}",
            f"{velocity:.2f}",
            "1" if running else "0",
        )
        for col, value in enumerate(values):
            item = QTableWidgetItem(value)
            item.setTextAlignment(Qt.AlignCenter)
            self.setItem(row, col, item)
        # Keep the last ~40 rows so the widget stays light.
        if self.rowCount() > 40:
            self.removeRow(0)
        self.scrollToBottom()
