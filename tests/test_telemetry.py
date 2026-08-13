import json
from pathlib import Path

from robotics_telemetry.csv_logger import CsvLogger
from robotics_telemetry.simulator import RobotSim
from robotics_telemetry.telemetry import Telemetry


def test_round_trip() -> None:
    sample = Telemetry(battery_pct=87.25, velocity_mps=1.42, running=True, distance_m=3.5)
    restored = Telemetry.from_json(sample.to_json())
    assert restored == sample
    payload = json.loads(sample.to_json())
    assert set(payload) == {"battery_pct", "velocity_mps", "running", "distance_m"}


def test_start_raises_velocity() -> None:
    plant = RobotSim()
    plant.start()
    last = plant.velocity_mps
    for _ in range(20):
        plant.step(0.1)
    assert plant.running
    assert plant.velocity_mps > last
    assert plant.battery_pct < 100.0
    assert plant.distance_m > 0.0


def test_stop_coasts_to_idle() -> None:
    plant = RobotSim()
    plant.start()
    for _ in range(30):
        plant.step(0.1)
    plant.stop()
    for _ in range(40):
        plant.step(0.1)
    assert not plant.running
    assert plant.velocity_mps < 0.05


def test_csv_header_and_row(tmp_path: Path) -> None:
    logger = CsvLogger(tmp_path)
    logger.write(
        Telemetry(battery_pct=99.1, velocity_mps=0.2, running=True, distance_m=0.4),
        monotonic_s=10.0,
    )
    logger.close()
    text = logger.path.read_text(encoding="utf-8").strip().splitlines()
    assert text[0].startswith("timestamp_iso")
    assert "99.10" in text[1]
    assert logger.rows_written == 1
