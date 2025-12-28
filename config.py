# config.py
from datetime import timedelta

DB_URL = "sqlite+aiosqlite:///./weather.db"

NATS_URL = "nats://127.0.0.1:4222"
NATS_SUBJECT_ITEMS = "items.updates"

WEATHER_UPDATE_PERIOD_SECONDS = 300  # каждые 5 минут

CITIES = [
    {"city": "Yekaterinburg", "latitude": 56.8389, "longitude": 60.6057},
    {"city": "Moscow", "latitude": 55.7558, "longitude": 37.6173},
]