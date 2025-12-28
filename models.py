from typing import Optional
from datetime import datetime
from sqlmodel import SQLModel, Field

class WeatherItem(SQLModel, table=True):
    __tablename__ = "items"

    id: Optional[int] = Field(default=None, primary_key=True)
    city: str
    latitude: float
    longitude: float
    temperature: float
    humidity: float
    wind_speed: float
    measured_at: datetime = Field(default_factory=datetime.utcnow)
    source: str = Field(default="manual")
