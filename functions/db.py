import os

import pymysql

SCHEMA = """
CREATE TABLE IF NOT EXISTS measurements (
    id          BIGINT AUTO_INCREMENT PRIMARY KEY,
    sensor_id   VARCHAR(64) NOT NULL,
    sensor_type VARCHAR(16) NOT NULL,
    value       DOUBLE      NOT NULL,
    unit        VARCHAR(16) NOT NULL,
    status      VARCHAR(16) NOT NULL,
    lat         DOUBLE      NOT NULL,
    lon         DOUBLE      NOT NULL,
    measured_at DATETIME(3) NOT NULL,
    received_at DATETIME(3) NOT NULL DEFAULT CURRENT_TIMESTAMP(3),
    UNIQUE KEY uq_sensor_time (sensor_id, measured_at)
)
"""

_connection = None


def connect() -> pymysql.connections.Connection:
    global _connection
    if _connection is None:
        _connection = pymysql.connect(
            host=os.environ["DB_HOST"],
            port=int(os.environ.get("DB_PORT", "3306")),
            user=os.environ["DB_USER"],
            password=os.environ["DB_PASSWORD"],
            database=os.environ["DB_NAME"],
            autocommit=True,
            connect_timeout=5,
            cursorclass=pymysql.cursors.DictCursor,
        )
        with _connection.cursor() as cur:
            cur.execute(SCHEMA)
    else:
        _connection.ping(reconnect=True)
    return _connection
