import asyncio
import httpx
from fastapi import APIRouter, Header, HTTPException, Depends, Request, BackgroundTasks

from src.config import config
from src.services.ai_clients import CommandParserClient

router = APIRouter()

async def verify_telegram_token(x_telegram_bot_api_secret_token: str = Header(None)):
    if x_telegram_bot_api_secret_token != config.telegram_secret_token:
        raise HTTPException(status_code=403, detail="Invalid token")

async def send_message(chat_id: int, text: str):
    url = f"https://api.telegram.org/bot{config.telegram_bot_token}/sendMessage"
    async with httpx.AsyncClient() as client:
        await client.post(url, json={"chat_id": chat_id, "text": text})

async def process_update_task(update: dict):
    message = update.get("message", {})
    from_user = message.get("from", {})
    user_id = from_user.get("id")

    if not user_id or user_id not in config.allowed_user_ids:
        return

    text = message.get("text")
    if text:
        chat_id = message["chat"]["id"]
        try:
            intent = await CommandParserClient.parse_intent(text)
            reply = f"Intent parsed: {intent}"
            # Core integration would route to InventoryService here
        except Exception as e:
            reply = f"Error processing: {e}"

        await send_message(chat_id, reply)

@router.post("/webhook", dependencies=[Depends(verify_telegram_token)])
async def telegram_webhook(request: Request, background_tasks: BackgroundTasks):
    update = await request.json()
    background_tasks.add_task(process_update_task, update)
    return {"status": "ok", "ack": True}
