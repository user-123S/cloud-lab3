from datetime import datetime, timezone

import db
from api import has_valid_key, response

QUERY = """
SELECT sensor_id, sensor_type, value, unit, status, lat, lon, measured_at
FROM measurements
WHERE sensor_id = %s AND measured_at BETWEEN %s AND %s
ORDER BY measured_at DESC
LIMIT %s
"""

EARLIEST = datetime(1970, 1, 1)
LATEST = datetime(9999, 12, 31)


def parse_time(value: str | None, default: datetime) -> datetime:
    if not value:
        return default
    moment = datetime.fromisoformat(value)
    if moment.tzinfo is not None:
        moment = moment.astimezone(timezone.utc).replace(tzinfo=None)
    return moment


def to_json(row: dict) -> dict:
    return {
        "sensor_id": row["sensor_id"],
        "sensor_type": row["sensor_type"],
        "value": row["value"],
        "unit": row["unit"],
        "status": row["status"],
        "location": {"lat": row["lat"], "lon": row["lon"]},
        "measured_at": row["measured_at"].isoformat(timespec="milliseconds") + "Z",
    }


def handler(event, context):
    if not has_valid_key(event):
        return response(401, {"error": "missing or invalid x-api-key"})

    sensor_id = event["pathParameters"]["sensor_id"]
    params = event.get("queryStringParameters") or {}
    try:
        start = parse_time(params.get("from"), EARLIEST)
        end = parse_time(params.get("to"), LATEST)
        limit = int(params.get("limit", "100"))
    except ValueError:
        return response(400, {"error": "from/to must be ISO 8601 time, limit must be an integer"})
    if not 1 <= limit <= 1000:
        return response(400, {"error": "limit must be between 1 and 1000"})

    with db.connect().cursor() as cur:
        cur.execute(QUERY, (sensor_id, start, end, limit))
        rows = cur.fetchall()
    return response(200, [to_json(row) for row in rows])
