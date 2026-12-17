import json
import logging
from datetime import datetime, timezone

import pymysql

import db

log = logging.getLogger()
log.setLevel(logging.INFO)

INSERT = """
INSERT INTO measurements (sensor_id, sensor_type, value, unit, status, lat, lon, measured_at)
VALUES (%(sensor_id)s, %(sensor_type)s, %(value)s, %(unit)s, %(status)s, %(lat)s, %(lon)s, %(measured_at)s)
ON DUPLICATE KEY UPDATE id = id
"""


def temperature(value: float, unit: str) -> tuple[float, str, bool]:
    if unit == "F":
        value = (value - 32) * 5 / 9
    elif unit == "K":
        value = value - 273.15
    return round(value, 2), "C", -40 <= value <= 85


def humidity(value: float, unit: str) -> tuple[float, str, bool]:
    return value, "%", 0 <= value <= 100


def light(value: float, unit: str) -> tuple[float, str, bool]:
    if unit == "klx":
        value = value * 1000
    return value, "lx", 0 <= value <= 120_000


PROCESSORS = {"temperature": temperature, "humidity": humidity, "light": light}


def to_row(m: dict) -> dict:
    value, unit, in_range = PROCESSORS[m["sensor_type"]](float(m["value"]), m["unit"])
    return {
        "sensor_id": m["sensor_id"],
        "sensor_type": m["sensor_type"],
        "value": value,
        "unit": unit,
        "status": "ok" if in_range else "out_of_range",
        "lat": m["location"]["lat"],
        "lon": m["location"]["lon"],
        "measured_at": datetime.fromisoformat(m["measured_at"]).astimezone(timezone.utc).replace(tzinfo=None),
    }


def handler(event, context):
    connection = db.connect()
    stats = {"saved": 0, "duplicates": 0, "out_of_range": 0, "skipped": 0, "failed": 0}
    failures = []

    for record in event["Records"]:
        try:
            row = to_row(json.loads(record["body"]))
        except (KeyError, TypeError, ValueError) as exc:
            log.error("skip broken message %s: %r", record["messageId"], exc)
            stats["skipped"] += 1
            continue

        try:
            with connection.cursor() as cur:
                inserted = cur.execute(INSERT, row)
        except pymysql.Error as exc:
            log.error("db error for message %s: %r", record["messageId"], exc)
            stats["failed"] += 1
            failures.append({"itemIdentifier": record["messageId"]})
            continue

        if not inserted:
            stats["duplicates"] += 1
        else:
            stats["saved"] += 1
            if row["status"] == "out_of_range":
                stats["out_of_range"] += 1
                log.warning("out of range: %s %s %s", row["sensor_id"], row["value"], row["unit"])

    log.info("batch of %d: %s", len(event["Records"]), stats)
    return {"batchItemFailures": failures}
