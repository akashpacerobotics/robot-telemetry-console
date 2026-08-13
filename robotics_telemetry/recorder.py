"""Window-capture helper used to produce the assignment demo video."""

from __future__ import annotations

from pathlib import Path

import cv2
import numpy as np
from PyQt5.QtCore import QObject, QTimer
from PyQt5.QtGui import QImage
from PyQt5.QtWidgets import QWidget


class FrameRecorder(QObject):
    def __init__(self, widget: QWidget, dest: Path, fps: int = 12) -> None:
        super().__init__(widget)
        self._widget = widget
        self._dest = dest
        self._fps = fps
        self._frames: list[np.ndarray] = []
        self._timer = QTimer(self)
        self._timer.timeout.connect(self._capture)

    def start(self) -> None:
        self._timer.start(int(1000 / self._fps))

    def stop(self) -> None:
        self._timer.stop()
        if not self._frames:
            return
        height, width, _ = self._frames[0].shape
        # Even dimensions keep picky players happy.
        width -= width % 2
        height -= height % 2
        writer = cv2.VideoWriter(
            str(self._dest),
            cv2.VideoWriter_fourcc(*"mp4v"),
            float(self._fps),
            (width, height),
        )
        for frame in self._frames:
            writer.write(frame[:height, :width])
        writer.release()

    def _capture(self) -> None:
        pixmap = self._widget.grab()
        image = pixmap.toImage().convertToFormat(QImage.Format_RGB888)
        width = image.width()
        height = image.height()
        ptr = image.bits()
        ptr.setsize(image.byteCount())
        arr = np.frombuffer(ptr, dtype=np.uint8).reshape(height, image.bytesPerLine() // 3, 3)
        rgb = np.ascontiguousarray(arr[:, :width, :])
        self._frames.append(cv2.cvtColor(rgb, cv2.COLOR_RGB2BGR))
