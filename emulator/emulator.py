import logging
import os
import random
import threading
import time
from dataclasses import dataclass
from datetime import datetime, timezone

import requests

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s")
log = logging.getLogger("emulator")

TARGET_URL = os.environ["TARGET_URL"]
API_KEY = os.environ["API_KEY"]
DURATION_SEC = int(os.getenv("DURATION_SEC", "300"))
REPORT_EVERY_SEC = 5
GLITCH_CHANCE = 0.01
FAULTY_VALUE = -999.0


@dataclass
class Sensor:
    sensor_id: str
    sensor_type: str
    unit: str
    interval_ms: int
    lat: float
    lon: float
    value: float
    step: float
    sent: int = 0
    errors: int = 0
    last_error: str = ""

    def measure(self) -> dict:
        self.value += random.uniform(-self.step, self.step)
        value = FAULTY_VALUE if random.random() < GLITCH_CHANCE else self.value
        return {
            "sensor_id": self.sensor_id,
            "sensor_type": self.sensor_type,
            "value": round(value, 2),
            "unit": self.unit,
            "location": {"lat": self.lat, "lon": self.lon},
            "measured_at": datetime.now(timezone.utc).isoformat(timespec="milliseconds").replace("+00:00", "Z"),
        }


def interval(name: str, default: int) -> int:
    value = int(os.getenv(name, default))
    if not 20 <= value <= 100:
        raise SystemExit(f"{name} must be between 20 and 100 ms, got {value}")
    return value


SENSORS = [
    Sensor("temp-lviv-01", "temperature", "F", interval("TEMPERATURE_INTERVAL_MS", 50), 49.8397, 24.0297, 68.0, 0.3),
    Sensor("hum-lviv-01", "humidity", "%", interval("HUMIDITY_INTERVAL_MS", 70), 49.8419, 24.0315, 55.0, 0.5),
    Sensor("light-lviv-01", "light", "lx", interval("LIGHT_INTERVAL_MS", 100), 49.8350, 24.0142, 800.0, 20.0),
]


def run(sensor: Sensor, stop: threading.Event) -> None:
    session = requests.Session()
    session.headers["x-api-key"] = API_KEY
    while not stop.is_set():
        try:
            reply = session.post(TARGET_URL, json=sensor.measure(), timeout=5)
            if reply.status_code == 202:
                sensor.sent += 1
            else:
                sensor.errors += 1
                sensor.last_error = f"HTTP {reply.status_code}: {reply.text[:200]}"
        except requests.RequestException as exc:
            sensor.errors += 1
            sensor.last_error = repr(exc)
        stop.wait(sensor.interval_ms / 1000)


def report() -> None:
    for s in SENSORS:
        line = f"{s.sensor_id:<14} sent={s.sent:<6} errors={s.errors}"
        if s.last_error:
            line += f"  last error: {s.last_error}"
            s.last_error = ""
        log.info(line)
    log.info("total sent=%d errors=%d", sum(s.sent for s in SENSORS), sum(s.errors for s in SENSORS))


def main() -> None:
    stop = threading.Event()
    threads = [threading.Thread(target=run, args=(s, stop)) for s in SENSORS]
    for t in threads:
        t.start()
    log.info("sending to %s for %d s", TARGET_URL, DURATION_SEC)

    finish = time.monotonic() + DURATION_SEC
    try:
        while time.monotonic() < finish:
            time.sleep(REPORT_EVERY_SEC)
            report()
    except KeyboardInterrupt:
        log.info("stopped by user")
    stop.set()
    for t in threads:
        t.join()
    report()


if __name__ == "__main__":
    main()
