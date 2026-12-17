import hmac
import json
import os

API_KEY = os.environ.get("API_KEY", "")


def response(status: int, body) -> dict:
    return {
        "statusCode": status,
        "headers": {"Content-Type": "application/json"},
        "body": json.dumps(body, ensure_ascii=False),
    }


def has_valid_key(event: dict) -> bool:
    key = (event.get("headers") or {}).get("x-api-key", "")
    return bool(API_KEY) and hmac.compare_digest(key.encode(), API_KEY.encode())
