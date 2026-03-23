import enum
import datetime
from sqlalchemy import Integer, String, Float, Date, DateTime, Text, Enum
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.sql import func

from src.db.database import Base

class ItemCategory(str, enum.Enum):
    fresh_food = "fresh_food"
    preserved_food = "preserved_food"
    tools = "tools"
    daily_consumption = "daily_consumption"
    pet = "pet"
    other = "other"  # Fallback logic

class Item(Base):
    __tablename__ = "items"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    name: Mapped[str] = mapped_column(String, index=True)
    quantity: Mapped[float] = mapped_column(Float, default=0.0)
    unit: Mapped[str | None] = mapped_column(String, nullable=True)
    location: Mapped[str] = mapped_column(String, index=True)
    expiration_date: Mapped[datetime.date | None] = mapped_column(Date, nullable=True)
    price_cents: Mapped[int | None] = mapped_column(Integer, nullable=True)
    category: Mapped[ItemCategory] = mapped_column(Enum(ItemCategory), index=True)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    last_notified_at: Mapped[datetime.datetime | None] = mapped_column(DateTime, nullable=True)
    
    # Timezones stored in UTC
    created_at: Mapped[datetime.datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    updated_at: Mapped[datetime.datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )
