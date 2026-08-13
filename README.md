# Robot Telemetry Console

PyQt5 operator GUI for a mock ROS 2 robot. The desktop app publishes start/stop commands, shows live battery and velocity, plots the stream, and writes a timestamped CSV log.

Built for **Ubuntu 22.04** + **ROS 2 Humble** + **Python 3** + **PyQt5**.

![Operator console](demo/screenshot.png)

## Architecture

```
┌──────────────────────────────────────────┐
│           MOCK ROS 2 NODE                │
│  pub  /telemetry   (battery, velocity)   │
│  sub  /cmd_start   /cmd_stop             │
└──────────────────┬───────────────────────┘
                   │ ROS 2 topics
┌──────────────────▼───────────────────────┐
│           PYQT5 DESKTOP APP              │
│  ┌────────────────────────────────────┐  │
│  │ Background thread (RosWorker)      │  │
│  │   rclpy.spin_once loop             │  │
│  │   forwards samples via Qt signals  │  │
│  └────────────────┬───────────────────┘  │
│  ┌────────────────▼───────────────────┐  │
│  │ Main UI thread                     │  │
│  │   Start / Stop                     │  │
│  │   Battery, velocity, link state    │  │
│  │   Live plot                        │  │
│  └────────────────┬───────────────────┘  │
└───────────────────┼──────────────────────┘
                    ▼
              CSV logging
```

The mock node is a **separate process**. The GUI never simulates the robot itself — it only talks over topics, the same way it would with real hardware.

### Topics

| Topic        | Type              | Direction        | Payload                                      |
|--------------|-------------------|------------------|----------------------------------------------|
| `/telemetry` | `std_msgs/String` | mock → GUI       | JSON: `battery_pct`, `velocity_mps`, `running`, `distance_m` |
| `/cmd_start` | `std_msgs/Empty`  | GUI → mock       | trigger                                      |
| `/cmd_stop`  | `std_msgs/Empty`  | GUI → mock       | trigger                                      |

JSON on a `String` topic is used so the project runs without a custom `.msg` package or `colcon` build.

## How ROS 2 and PyQt share the process

Qt (`QApplication.exec_`) and ROS 2 (`rclpy.spin`) are both **blocking event loops**. They cannot run on the same thread. If you spin ROS on the UI thread the window freezes; if you touch widgets from a ROS callback you get undefined Qt behavior (and usually a crash).

The split used here:

```
UI thread                         RosWorker (QThread)
────────                          ───────────────────
QApplication.exec_()              rclpy.init()
widgets, plot, CSV                create _BridgeNode
                                  loop:
Start clicked ── queue.Queue ──►    publish /cmd_start
                                    rclpy.spin_once(0.05s)
                 pyqtSignal      ◄── /telemetry callback
_on_telemetry()                     (Telemetry dataclass)
update labels + plot + CSV
```

Rules that keep it safe:

1. **All rclpy objects live on the worker.** The node, publishers, and subscriber are created inside `RosWorker.run()`, not in `QThread.__init__` (which still runs on the UI thread).
2. **ROS callbacks never touch widgets.** The subscription handler only parses JSON and emits `RosWorker.telemetry`.
3. **Signals are queued.** `pyqtSignal` with an auto connection across threads becomes a `Qt.QueuedConnection`, so the slot runs on the UI thread on the next event-loop iteration.
4. **Commands go the other way through a `queue.Queue`.** The Start/Stop slots call `request_start()` / `request_stop()`. The worker drains that queue and publishes `Empty` messages. The UI thread never calls `publisher.publish()`.
5. **Link state is derived on the UI thread.** A 200 ms watchdog treats the robot as disconnected if no sample arrives for 1.5 s.

The whole path is in `robotics_telemetry/ros_worker.py` (worker + node) and `robotics_telemetry/main_window.py` (slots).

## Run

```bash
source /opt/ros/humble/setup.bash
sudo apt install python3-pyqt5 python3-pyqtgraph   # if needed
cd /path/to/robot-telemetry-console
```

One process pair (mock node + GUI):

```bash
./scripts/run.sh
```

Or two terminals, closer to a real robot + operator station:

```bash
./scripts/run_mock_node.sh      # terminal 1
./scripts/run_gui.sh            # terminal 2
```

The GUI also accepts `--with-sim` to spawn the mock node itself.

### CSV log

Each session writes `logs/telemetry_YYYYMMDD_HHMMSS.csv`:

```
timestamp_iso,elapsed_s,battery_pct,velocity_mps,running,distance_m
```

The left rail of the window shows the file path, sample count, and a live tail of the same rows.

## Layout

```
robotics_telemetry/
  mock_node.py      mock ROS 2 plant
  simulator.py      battery / velocity model
  ros_worker.py     background rclpy thread
  main_window.py    UI thread
  plot_widget.py    rolling pyqtgraph canvas
  csv_logger.py     timestamped CSV
  app.py            entry point
scripts/            launch helpers
tests/              plant + logger unit tests
demo/demo.mp4       short walkthrough
```

## Tests

```bash
source /opt/ros/humble/setup.bash
PYTHONPATH=. python3 -m pytest tests -q
```

## Demo

- [`demo/demo.mp4`](demo/demo.mp4) — app on Ubuntu, Start/Stop, live plot, CSV tail
- [`demo/telemetry_sample.csv`](demo/telemetry_sample.csv) — log from that run
- [`demo/screenshot.png`](demo/screenshot.png) — console while the robot is driving
