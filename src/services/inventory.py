from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from sqlalchemy import func
import datetime
from src.db.models import Item, ItemCategory

class InventoryService:
    @staticmethod
    async def get_all_items(session: AsyncSession):
        result = await session.execute(select(Item))
        return result.scalars().all()

    @staticmethod
    async def add_item(session: AsyncSession, data: dict) -> Item:
        category_str = data.get("category", "other").lower()
        try:
            category = ItemCategory(category_str)
        except ValueError:
            category = ItemCategory.other

        location = data.get("location", "Unknown").strip()
        name = data.get("name", "Unknown Item").strip()

        stmt = select(Item).where(
            func.lower(Item.name) == name.lower(),
            func.lower(Item.location) == location.lower()
        )
        result = await session.execute(stmt)
        existing = result.scalars().first()

        qty = float(data.get("quantity", 1.0))

        if existing:
            existing.quantity += qty
            await session.commit()
            await session.refresh(existing)
            return existing

        new_item = Item(
            name=name,
            quantity=qty,
            unit=data.get("unit"),
            location=location,
            category=category,
            price_cents=data.get("price_cents"),
            expiration_date=data.get("expiration_date")
        )
        session.add(new_item)
        await session.commit()
        await session.refresh(new_item)
        return new_item

    @staticmethod
    async def remove_item(session: AsyncSession, data: dict) -> Item | None:
        location = data.get("location", "").strip()
        name = data.get("name", "").strip()

        stmt = select(Item).where(
            func.lower(Item.name) == name.lower()
        )
        if location:
            stmt = stmt.where(func.lower(Item.location) == location.lower())

        result = await session.execute(stmt)
        existing = result.scalars().first()

        if not existing:
            return None

        qty_to_remove = float(data.get("quantity", 1.0))
        existing.quantity -= qty_to_remove

        if existing.quantity <= 0.0:
            await session.delete(existing)
        else:
            session.add(existing)

        await session.commit()
        return existing
