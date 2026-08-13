"""ROS 2 worker thread.

Qt's QApplication.exec() and rclpy.spin() are both blocking loops, so they
cannot share a thread. This QThread is the only place rclpy runs:

  UI thread  ──queue.Queue──►  RosWorker.request_start/stop()
                                publishes /cmd_start or /cmd_stop

  RosWorker  ──pyqtSignal──►   UI slots (queued connection)
  /telemetry callback             widgets update on the UI thread

ROS callbacks fire on this worker. Widgets are never touched from here.
"""

from __future__ import annotations

import queue
from typing import Optional

import rclpy
from PyQt5.QtCore import QThread, pyqtSignal
from rclpy.node import Node
from std_msgs.msg import Empty, String

from robotics_telemetry.config import (
    CMD_START_TOPIC,
    CMD_STOP_TOPIC,
    TELEMETRY_TOPIC,
)
from robotics_telemetry.telemetry import Telemetry


class _BridgeNode(Node):
    """Thin rclpy node owned by the worker thread."""

    def __init__(self, on_telemetry) -> None:
        super().__init__("telemetry_gui_bridge")
        self._on_telemetry = on_telemetry
        self._start_pub = self.create_publisher(Empty, CMD_START_TOPIC, 10)
        self._stop_pub = self.create_publisher(Empty, CMD_STOP_TOPIC, 10)
        self.create_subscription(String, TELEMETRY_TOPIC, self._cb, 10)
        self.get_logger().info("GUI bridge subscribed to " + TELEMETRY_TOPIC)

    def _cb(self, msg: String) -> None:
        try:
            sample = Telemetry.from_json(msg.data)
        except (ValueError, KeyError, TypeError) as exc:
            self.get_logger().warn(f"bad telemetry: {exc}")
            return
        self._on_telemetry(sample)

    def publish_start(self) -> None:
        self._start_pub.publish(Empty())
        self.get_logger().info("published /cmd_start")

    def publish_stop(self) -> None:
        self._stop_pub.publish(Empty())
        self.get_logger().info("published /cmd_stop")


class RosWorker(QThread):
    telemetry = pyqtSignal(object)
    status = pyqtSignal(str)
    failed = pyqtSignal(str)

    def __init__(self) -> None:
        super().__init__()
        self._commands: queue.Queue[str] = queue.Queue()
        self._stop_flag = False
        self._node: Optional[_BridgeNode] = None

    def request_start(self) -> None:
        self._commands.put("start")

    def request_stop(self) -> None:
        self._commands.put("stop")

    def shutdown(self) -> None:
        self._stop_flag = True

    def run(self) -> None:
        try:
            rclpy.init(args=None)
        except Exception as exc:  # pragma: no cover - environment failure
            self.failed.emit(f"rclpy.init failed: {exc}")
            return

        try:
            self._node = _BridgeNode(self.telemetry.emit)
            self.status.emit("ROS bridge running")
            while not self._stop_flag:
                self._drain_commands()
                rclpy.spin_once(self._node, timeout_sec=0.05)
        except Exception as exc:  # pragma: no cover
            self.failed.emit(str(exc))
        finally:
            if self._node is not None:
                self._node.destroy_node()
                self._node = None
            if rclpy.ok():
                rclpy.shutdown()
            self.status.emit("ROS bridge stopped")

    def _drain_commands(self) -> None:
        if self._node is None:
            return
        while True:
            try:
                cmd = self._commands.get_nowait()
            except queue.Empty:
                return
            if cmd == "start":
                self._node.publish_start()
            elif cmd == "stop":
                self._node.publish_stop()
