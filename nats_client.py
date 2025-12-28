import json
from typing import Optional, Callable, Awaitable

import nats

from config import NATS_URL, NATS_SUBJECT_ITEMS

nc: Optional[nats.NATS] = None


async def connect_nats() -> None:
    global nc
    if nc is None or nc.is_closed:
        nc = await nats.connect(servers=[NATS_URL])


async def close_nats() -> None:
    global nc
    if nc and not nc.is_closed:
        await nc.drain()
        nc = None


async def publish_item_update(event_type: str, data: dict) -> None:
    """
    Публикуем событие об изменении данных в канал NATS_SUBJECT_ITEMS.
    """
    if nc is None or nc.is_closed:
        return
    message = {
        "type": event_type,
        "data": data,
    }
    await nc.publish(NATS_SUBJECT_ITEMS, json.dumps(message).encode("utf-8"))


async def subscribe_item_updates(
    handler: Callable[[dict], Awaitable[None]]
) -> None:
    """
    Подписка на канал items.updates. На каждое сообщение вызываем handler(payload_dict).
    """
    if nc is None or nc.is_closed:
        return

    async def _cb(msg):
        try:
            payload = json.loads(msg.data.decode("utf-8"))
        except Exception:
            payload = {"raw": msg.data.decode("utf-8", errors="ignore")}
        await handler(payload)

    await nc.subscribe(NATS_SUBJECT_ITEMS, cb=_cb)