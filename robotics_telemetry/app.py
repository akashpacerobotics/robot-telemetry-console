"""Application entry point: UI thread + ROS worker thread."""

from __future__ import annotations

import argparse
import os
import signal
import subprocess
import sys
from pathlib import Path

from PyQt5.QtCore import Qt, QTimer
from PyQt5.QtWidgets import QApplication

from robotics_telemetry.csv_logger import CsvLogger
from robotics_telemetry.main_window import MainWindow
from robotics_telemetry.ros_worker import RosWorker
from robotics_telemetry.styles import QSS


def _project_root() -> Path:
    return Path(__file__).resolve().parent.parent


def _spawn_mock_node() -> subprocess.Popen:
    env = os.environ.copy()
    root = str(_project_root())
    env["PYTHONPATH"] = root + os.pathsep + env.get("PYTHONPATH", "")
    return subprocess.Popen(
        [sys.executable, "-m", "robotics_telemetry.mock_node"],
        cwd=root,
        env=env,
    )


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Robot telemetry console")
    parser.add_argument(
        "--with-sim",
        action="store_true",
        help="Spawn the mock ROS 2 robot node in a child process.",
    )
    parser.add_argument(
        "--demo",
        action="store_true",
        help="Auto-press Start then Stop for a short recorded walkthrough.",
    )
    parser.add_argument(
        "--record",
        metavar="PATH",
        help="Write a window-capture MP4 (used with --demo).",
    )
    parser.add_argument(
        "--log-dir",
        default=None,
        help="Directory for the CSV log (default: ./logs).",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)

    # Make Ctrl+C reach Qt instead of being swallowed until the window closes.
    signal.signal(signal.SIGINT, signal.SIG_DFL)

    sim: subprocess.Popen | None = None
    if args.with_sim or args.demo:
        sim = _spawn_mock_node()

    app = QApplication(sys.argv)
    app.setStyle("Fusion")
    app.setStyleSheet(QSS)

    log_dir = Path(args.log_dir) if args.log_dir else _project_root() / "logs"
    logger = CsvLogger(log_dir)
    worker = RosWorker()
    window = MainWindow(worker, logger)
    worker.start()
    window.show()
    window.raise_()
    window.activateWindow()

    recorder = None
    if args.record:
        from robotics_telemetry.recorder import FrameRecorder

        dest = Path(args.record)
        dest.parent.mkdir(parents=True, exist_ok=True)
        recorder = FrameRecorder(window, dest)
        QTimer.singleShot(250, recorder.start)

    if args.demo:
        # Clicks on the live display must not fight the scripted walkthrough.
        window.setAttribute(Qt.WA_TransparentForMouseEvents, True)
        QTimer.singleShot(1800, window._on_start)
        QTimer.singleShot(13000, window._on_stop)

        def _snapshot() -> None:
            shot = _project_root() / "demo" / "screenshot.png"
            shot.parent.mkdir(parents=True, exist_ok=True)
            window.grab().save(str(shot), "PNG")

        QTimer.singleShot(7000, _snapshot)

        def _finish() -> None:
            if recorder is not None:
                recorder.stop()
            window.close()
            app.quit()

        QTimer.singleShot(16500, _finish)

    code = app.exec_()

    worker.shutdown()
    worker.wait(2000)
    logger.close()
    if sim is not None and sim.poll() is None:
        sim.terminate()
        try:
            sim.wait(timeout=3)
        except subprocess.TimeoutExpired:
            sim.kill()
    return code


if __name__ == "__main__":
    sys.exit(main())
