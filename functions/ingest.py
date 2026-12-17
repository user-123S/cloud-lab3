import base64
import json
import os
from datetime import datetime

import boto3

from api import has_valid_key, response

SENSOR_TYPES = ("temperature", "humidity", "light")

sqs = boto3.client("sqs")


def is_number(value) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def is_utc_time(value) -> bool:
    if not isinstance(value, str):
        return False
    try:
        offset = datetime.fromisoformat(value).utcoffset()
    except ValueError:
        return False
    return offset is not None and offset.total_seconds() == 0


def validate(m) -> list[str]:
    if not isinstance(m, dict):
        return ["body must be a JSON object"]

    errors = []
    if not isinstance(m.get("sensor_id"), str) or not m["sensor_id"]:
        errors.append("sensor_id: non-empty string required")
    if m.get("sensor_type") not in SENSOR_TYPES:
        errors.append(f"sensor_type: must be one of {', '.join(SENSOR_TYPES)}")
    if not is_number(m.get("value")):
        errors.append("value: number required")
    if not isinstance(m.get("unit"), str) or not m["unit"]:
        errors.append("unit: non-empty string required")
    location = m.get("location")
    if not isinstance(location, dict) or not is_number(location.get("lat")) or not is_number(location.get("lon")):
        errors.append("location: object with numeric lat and lon required")
    if not is_utc_time(m.get("measured_at")):
        errors.append("measured_at: ISO 8601 time in UTC required, e.g. 2026-12-16T10:00:00.000Z")
    return errors


def handler(event, context):
    if not has_valid_key(event):
        return response(401, {"error": "missing or invalid x-api-key"})

    body = event.get("body") or ""
    if event.get("isBase64Encoded"):
        body = base64.b64decode(body).decode()
    try:
        measurement = json.loads(body)
    except json.JSONDecodeError:
        return response(400, {"errors": ["body must be valid JSON"]})

    errors = validate(measurement)
    if errors:
        return response(400, {"errors": errors})

    sent = sqs.send_message(QueueUrl=os.environ["QUEUE_URL"], MessageBody=json.dumps(measurement))
    return response(202, {"message_id": sent["MessageId"]})
