from typing import Optional
from datetime import datetime
from pydantic import BaseModel

class ItemBase(BaseModel):
    city: str
    latitude: float
    longitude: float
    temperature: float
    humidity: float
    wind_speed: float

class ItemCreate(ItemBase):
    pass

class ItemUpdate(BaseModel):
    city: Optional[str] = None
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    temperature: Optional[float] = None
    humidity: Optional[float] = None
    wind_speed: Optional[float] = None

class Item(ItemBase):
    id: int
    measured_at: datetime
    source: str

    class Config:
        from_attributes = True