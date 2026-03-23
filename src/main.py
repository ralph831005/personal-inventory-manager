from fastapi import FastAPI
from contextlib import asynccontextmanager

from src.app.bot import router as bot_router
from src.app.scheduler import setup_scheduler
from src.db.database import engine, Base

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Initialize DB (creates sqlite tables if absent)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    
    # Init scheduler
    setup_scheduler()
    
    yield

app = FastAPI(title="Household Inventory Assistant", lifespan=lifespan)
app.include_router(bot_router)

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("src.main:app", host="0.0.0.0", port=8000, reload=True)
