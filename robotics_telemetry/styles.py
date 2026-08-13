"""Application-wide Qt stylesheet. Dark mission-control palette."""

QSS = """
QWidget {
    background: #0b0f14;
    color: #dbe4ee;
    font-family: "Ubuntu", "Noto Sans", "DejaVu Sans", sans-serif;
    font-size: 13px;
}

QMainWindow, QDialog {
    background: #0b0f14;
}

QLabel#title {
    font-size: 16px;
    font-weight: 700;
    letter-spacing: 1.2px;
    color: #eef4fa;
}

QLabel#subtitle {
    color: #7d8b9a;
    font-size: 11px;
    letter-spacing: 0.8px;
}

QLabel#section {
    color: #7d8b9a;
    font-size: 10px;
    font-weight: 700;
    letter-spacing: 1.4px;
}

QFrame#rail, QFrame#plotFrame, QFrame#metricCard, QFrame#statusStrip {
    background: #141a22;
    border: 1px solid #2a3444;
    border-radius: 10px;
}

QFrame#metricCard {
    padding: 4px;
}

QLabel#metricLabel {
    color: #7d8b9a;
    font-size: 10px;
    font-weight: 700;
    letter-spacing: 1.2px;
}

QLabel#metricValue {
    font-family: "Ubuntu Mono", "DejaVu Sans Mono", monospace;
    font-size: 28px;
    font-weight: 700;
    color: #eef4fa;
}

QLabel#metricUnit {
    color: #7d8b9a;
    font-size: 11px;
}

QLabel#footer {
    color: #5c6b7a;
    font-size: 11px;
    font-family: "Ubuntu Mono", "DejaVu Sans Mono", monospace;
}

QPushButton#startBtn, QPushButton#stopBtn {
    border: none;
    border-radius: 8px;
    font-weight: 700;
    letter-spacing: 1px;
    min-height: 44px;
    font-size: 13px;
}

QPushButton#startBtn {
    background: #1b7a4e;
    color: #effff6;
}
QPushButton#startBtn:hover { background: #21945e; }
QPushButton#startBtn:pressed { background: #15653f; }
QPushButton#startBtn:disabled { background: #1a2a22; color: #4d6258; }

QPushButton#stopBtn {
    background: #8d342c;
    color: #fff5f3;
}
QPushButton#stopBtn:hover { background: #a73d33; }
QPushButton#stopBtn:pressed { background: #722821; }
QPushButton#stopBtn:disabled { background: #2a1c1b; color: #6a5250; }

QProgressBar {
    background: #0b0f14;
    border: 1px solid #2a3444;
    border-radius: 4px;
    max-height: 10px;
    text-align: center;
}
QProgressBar::chunk {
    background: #2ee6d6;
    border-radius: 3px;
}
QProgressBar#batteryLow::chunk {
    background: #f5b942;
}
QProgressBar#batteryCritical::chunk {
    background: #ff6b5a;
}

QTableWidget {
    background: #0e1319;
    alternate-background-color: #141a22;
    border: 1px solid #2a3444;
    border-radius: 8px;
    gridline-color: #1e2733;
    font-family: "Ubuntu Mono", "DejaVu Sans Mono", monospace;
    font-size: 11px;
}
QHeaderView::section {
    background: #141a22;
    color: #7d8b9a;
    border: none;
    border-bottom: 1px solid #2a3444;
    padding: 4px 6px;
    font-size: 10px;
    letter-spacing: 0.6px;
}
QTableWidget::item { padding: 2px 4px; }

QScrollBar:vertical {
    background: #0b0f14;
    width: 8px;
    margin: 0;
}
QScrollBar::handle:vertical {
    background: #2a3444;
    border-radius: 4px;
}
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height: 0; }
"""
