from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger
from sqlalchemy.future import select
import datetime
from zoneinfo import ZoneInfo

from src.db.database import AsyncSessionLocal
from src.db.models import Item
from src.app.bot import send_message
from src.config import config

scheduler = AsyncIOScheduler()

async def check_expirations():
    async with AsyncSessionLocal() as session:
        today = datetime.datetime.now(datetime.timezone.utc).date()
        threshold = today + datetime.timedelta(days=15)
        
        stmt = select(Item).where(
            Item.expiration_date <= threshold
        )
        result = await session.execute(stmt)
        items = result.scalars().all()

        expiring = []
        for item in items:
            # Prevent consecutive spamming (only notify once a day)
            if not item.last_notified_at or (datetime.datetime.now(datetime.timezone.utc) - item.last_notified_at).days >= 1:
                expiring.append(item)
                item.last_notified_at = datetime.datetime.now(datetime.timezone.utc)
        
        if expiring and config.allowed_user_ids:
            chat_id = config.allowed_user_ids[0]  # Just use primary user for alerts MVP
            text = "⚠️ Daily Expiration Warning ⚠️\n"
            for item in expiring:
                text += f"- {item.name} in {item.location} expires {item.expiration_date}\n"
            
            await send_message(chat_id, text)
            await session.commit()

def setup_scheduler():
    scheduler.add_job(
        check_expirations,
        trigger=CronTrigger(hour=9, timezone=ZoneInfo("America/Los_Angeles")),
        id="daily_expiration_check",
        replace_existing=True
    )
    scheduler.start()
