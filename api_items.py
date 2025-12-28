from typing import List

from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from db import get_db
from models import WeatherItem
from schemas import Item, ItemCreate, ItemUpdate
from nats_client import publish_item_update
from tasks_scheduler import background_weather_service


router = APIRouter()


@router.get("/items", response_model=List[Item])
async def get_items(db: AsyncSession = Depends(get_db)):
    stmt = select(WeatherItem)
    result = await db.execute(stmt)
    items = result.scalars().all()
    return items


@router.get("/items/{item_id}", response_model=Item)
async def get_item(item_id: int, db: AsyncSession = Depends(get_db)):
    item = await db.get(WeatherItem, item_id)
    if not item:
        raise HTTPException(status_code=404, detail="Item not found")
    return item


@router.post("/items", response_model=Item, status_code=201)
async def create_item(
    payload: ItemCreate,
    db: AsyncSession = Depends(get_db),
):
    item = WeatherItem(
        city=payload.city,
        latitude=payload.latitude,
        longitude=payload.longitude,
        temperature=payload.temperature,
        humidity=payload.humidity,
        wind_speed=payload.wind_speed,
        source="manual",
    )
    db.add(item)
    await db.commit()
    await db.refresh(item)

    item_data = {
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

    # ТОЛЬКО публикация в NATS, без прямого WebSocket
    await publish_item_update("item_created", item_data)

    return item


@router.patch("/items/{item_id}", response_model=Item)
async def update_item(
    item_id: int,
    payload: ItemUpdate,
    db: AsyncSession = Depends(get_db),
):
    item = await db.get(WeatherItem, item_id)
    if not item:
        raise HTTPException(status_code=404, detail="Item not found")

    update_data = payload.dict(exclude_unset=True)
    for key, value in update_data.items():
        if hasattr(item, key) and value is not None:
            setattr(item, key, value)

    await db.commit()
    await db.refresh(item)

    item_data = {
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

    await publish_item_update("item_updated", item_data)

    return item


@router.delete("/items/{item_id}", status_code=204)
async def delete_item(
    item_id: int,
    db: AsyncSession = Depends(get_db),
):
    item = await db.get(WeatherItem, item_id)
    if not item:
        raise HTTPException(status_code=404, detail="Item not found")

    item_data = {
        "id": item.id,
        "city": item.city,
    }

    await db.delete(item)
    await db.commit()

    # Исправляем тип события на item_deleted
    await publish_item_update("item_deleted", item_data)

    return None


@router.post("/tasks/run", status_code=202)
async def run_weather_task(background_tasks: BackgroundTasks):
    """
    Ручной запуск фоновой задачи обновления погоды.
    """

    async def _run():
        await background_weather_service.run_once()

    background_tasks.add_task(_run)

    return {
        "message": "Weather background task started",
        "status": "accepted",
    }
