"""Shared ROS 2 topic names and simulation defaults."""

TELEMETRY_TOPIC = "/telemetry"
CMD_START_TOPIC = "/cmd_start"
CMD_STOP_TOPIC = "/cmd_stop"

# Mock robot publish rate. The GUI treats the link as down if this goes silent.
TELEMETRY_HZ = 10.0
CONNECTION_TIMEOUT_S = 1.5

# First-order velocity response and a slightly accelerated drain so a
# 15-second demo still shows a visible battery trend.
CRUISE_VELOCITY_MPS = 1.55
VELOCITY_TIME_CONSTANT_S = 0.85
RUNNING_DRAIN_PCT_PER_S = 0.55
IDLE_DRAIN_PCT_PER_S = 0.02
LOW_BATTERY_PCT = 20.0

PLOT_WINDOW_S = 30.0
CSV_DIRNAME = "logs"
