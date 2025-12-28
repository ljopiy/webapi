from typing import List, Dict, Any
from datetime import datetime

import httpx

from config import CITIES


OPEN_METEO_URL = "https://api.open-meteo.com/v1/forecast"


async def fetch_weather_for_city(lat: float, lon: float) -> Dict[str, Any]:
    """
    Запрос текущей погоды для одной точки.
    Используем current_weather, т.к. проще всего получить температуру и ветер.
    Влажность можем взять из блока hourly при необходимости.
    """
    params = {
        "latitude": lat,
        "longitude": lon,
        "current_weather": "true",
        "hourly": "relativehumidity_2m,wind_speed_10m",
        "timezone": "auto",
    }

    async with httpx.AsyncClient(timeout=10.0) as client:
        resp = await client.get(OPEN_METEO_URL, params=params)
        resp.raise_for_status()
        data = resp.json()

    # current_weather: temperature, windspeed, time
    current = data.get("current_weather", {})
    temperature = current.get("temperature")
    wind_speed = current.get("windspeed")

    # возьмём влажность как последнюю точку из hourly.relativehumidity_2m, если есть
    humidity = None
    hourly = data.get("hourly", {})
    rh_list = hourly.get("relativehumidity_2m") or []
    time_list = hourly.get("time") or []

    if rh_list and time_list:
        # предположим, что последняя точка — самая свежая
        humidity = rh_list[-1]
        # можно также использовать время time_list[-1] при желании

    # время измерения берём из current_weather.time, если есть
    measured_at_str = current.get("time")
    if measured_at_str:
        # Open‑Meteo отдаёт ISO8601, datetime сам разберёт
        measured_at = datetime.fromisoformat(measured_at_str)
    else:
        measured_at = datetime.utcnow()

    return {
        "temperature": float(temperature) if temperature is not None else 0.0,
        "humidity": float(humidity) if humidity is not None else 0.0,
        "wind_speed": float(wind_speed) if wind_speed is not None else 0.0,
        "measured_at": measured_at,
    }


async def fetch_weather_for_all_cities() -> List[Dict[str, Any]]:
    """
    Возвращает список измерений для всех городов из config.CITIES.
    Каждый элемент: {city, latitude, longitude, temperature, humidity, wind_speed, measured_at}
    """
    results: List[Dict[str, Any]] = []

    for record in CITIES:
        city = record["city"]
        lat = record["latitude"]
        lon = record["longitude"]

        weather = await fetch_weather_for_city(lat, lon)

        results.append(
            {
                "city": city,
                "latitude": lat,
                "longitude": lon,
                "temperature": weather["temperature"],
                "humidity": weather["humidity"],
                "wind_speed": weather["wind_speed"],
                "measured_at": weather["measured_at"],
            }
        )

    return results