import asyncio

from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware

from db import init_db
from api_items import router as items_router
from ws_items import manager
from nats_client import connect_nats, close_nats, subscribe_item_updates
from tasks_scheduler import background_weather_service


app = FastAPI(title="Weather API", version="1.0")


# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


# WebSocket
@app.websocket("/ws/items")
async def websocket_items_endpoint(websocket: WebSocket):
    await manager.connect(websocket)
    try:
        while True:
            # можно принимать сообщения от клиента, но нам достаточно держать соединение
            await websocket.receive_text()
    except WebSocketDisconnect:
        await manager.disconnect(websocket)


# Подписчик NATS -> WebSocket 
async def nats_message_handler(payload: dict) -> None:
    """
    Обработчик сообщений из NATS (канал items.updates).
    Просто отправляет их всем WebSocket‑клиентам как есть.
    """
    await manager.broadcast_item_event(
        event_type=payload.get("type", "nats_event"),
        data=payload.get("data", payload),
    )


@app.on_event("startup")
async def on_startup():
    # 1) Инициализируем БД (создаём таблицы)
    await init_db()

    # 2) Подключаемся к NATS и подписываемся на канал
    await connect_nats()
    await subscribe_item_updates(nats_message_handler)

    # 3) Запускаем фоновую периодическую задачу
    asyncio.create_task(background_weather_service.periodic_task())
    print("Background weather service started")


@app.on_event("shutdown")
async def on_shutdown():
    await close_nats()
    print("NATS connection closed")


# Подключаем REST‑роутер с /items и /tasks/run
app.include_router(items_router)