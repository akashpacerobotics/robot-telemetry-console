"""Mock ROS 2 robot node.

Publishes simulated battery/velocity on /telemetry and reacts to
/cmd_start and /cmd_stop. This is a standalone process — the GUI never
owns the plant, it only talks over topics.
"""

from __future__ import annotations

import time

import rclpy
from rclpy.executors import ExternalShutdownException
from rclpy.node import Node
from std_msgs.msg import Empty, String

from robotics_telemetry.config import (
    CMD_START_TOPIC,
    CMD_STOP_TOPIC,
    TELEMETRY_HZ,
    TELEMETRY_TOPIC,
)
from robotics_telemetry.simulator import RobotSim


class MockRobotNode(Node):
    def __init__(self) -> None:
        super().__init__("mock_robot")
        self._sim = RobotSim()
        self._last_tick = time.monotonic()

        self._pub = self.create_publisher(String, TELEMETRY_TOPIC, 10)
        self.create_subscription(Empty, CMD_START_TOPIC, self._on_start, 10)
        self.create_subscription(Empty, CMD_STOP_TOPIC, self._on_stop, 10)
        self.create_timer(1.0 / TELEMETRY_HZ, self._on_timer)

        self.get_logger().info(
            f"mock robot up  pub={TELEMETRY_TOPIC}  "
            f"subs={CMD_START_TOPIC},{CMD_STOP_TOPIC}"
        )

    def _on_start(self, _msg: Empty) -> None:
        self._sim.start()
        self.get_logger().info("START — driving")

    def _on_stop(self, _msg: Empty) -> None:
        self._sim.stop()
        self.get_logger().info("STOP — coasting to idle")

    def _on_timer(self) -> None:
        now = time.monotonic()
        dt = now - self._last_tick
        self._last_tick = now
        sample = self._sim.step(dt)
        msg = String()
        msg.data = sample.to_json()
        self._pub.publish(msg)


def main() -> None:
    rclpy.init()
    node = MockRobotNode()
    try:
        rclpy.spin(node)
    except (KeyboardInterrupt, ExternalShutdownException):
        pass
    finally:
        node.destroy_node()
        if rclpy.ok():
            rclpy.shutdown()


if __name__ == "__main__":
    main()
