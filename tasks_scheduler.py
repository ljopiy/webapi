import asyncio
from datetime import datetime
from typing import Optional

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from config import WEATHER_UPDATE_PERIOD_SECONDS
from db import async_session_maker
from models import WeatherItem
from weather_service import fetch_weather_for_all_cities
from ws_items import manager
from nats_client import publish_item_update


class BackgroundWeatherService:
    def __init__(self) -> None:
        self.is_running: bool = False
        self.last_run: Optional[datetime] = None

    async def run_once(self) -> dict:
        """
        Один запуск: запросить погоду, сохранить новые записи, отправить события.
        """
        self.is_running = True
        async with async_session_maker() as db:  # type: AsyncSession
            try:
                measurements = await fetch_weather_for_all_cities()

                saved_items = []

                for m in measurements:
                    # можно сделать проверку на дубли (по городу и времени),
                    # чтобы не плодить одинаковые записи
                    stmt = (
                        select(WeatherItem)
                        .where(WeatherItem.city == m["city"])
                        .where(WeatherItem.measured_at == m["measured_at"])
                    )
                    result = await db.execute(stmt)
                    existing = result.scalar_one_or_none()

                    if existing:
                        continue

                    item = WeatherItem(
                        city=m["city"],
                        latitude=m["latitude"],
                        longitude=m["longitude"],
                        temperature=m["temperature"],
                        humidity=m["humidity"],
                        wind_speed=m["wind_speed"],
                        measured_at=m["measured_at"],
                        source="open-meteo",
                    )
                    db.add(item)
                    saved_items.append(item)

                if saved_items:
                    await db.commit()
                    for item in saved_items:
                        await db.refresh(item)

                    # отправляем одно агрегированное событие
                    data_for_ws = [
                        {
                            "id": item.id,
                            "city": item.city,
                            "latitude": item.latitude,
                            "longitude": item.longitude,
                            "temperature": item.temperature,
                            "humidity": item.humidity,
                            "wind_speed": item.wind_speed,
                            "measured_at": item.measured_at.isoformat(),
                            "source": item.source,
                        }
                        for item in saved_items
                    ]
                    
                    await publish_item_update(
                        "items_imported",
                        {"count": len(saved_items), "items": data_for_ws},
                    )

                    self.last_run = datetime.utcnow()
                    self.is_running = False
                    return {
                        "imported": len(saved_items),
                        "total_fetched": len(measurements),
                    }

                self.last_run = datetime.utcnow()
                self.is_running = False
                return {
                    "imported": 0,
                    "total_fetched": len(measurements),
                    "message": "No new items",
                }

            except Exception as e:
                self.is_running = False
                return {"error": str(e)}

    async def periodic_task(self) -> None:
        """
        Бесконечный цикл: раз в WEATHER_UPDATE_PERIOD_SECONDS запускаем run_once().
        """
        while True:
            try:
                await self.run_once()
            except Exception as e:
                # можно залогировать
                print(f"[BackgroundWeatherService] Error: {e}")
            await asyncio.sleep(WEATHER_UPDATE_PERIOD_SECONDS)


background_weather_service = BackgroundWeatherService()