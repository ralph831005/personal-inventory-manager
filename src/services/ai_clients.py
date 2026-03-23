import json
from openai import AsyncOpenAI
from src.config import config

client = AsyncOpenAI(api_key=config.openai_api_key)

class VisionClient:
    @staticmethod
    async def process_image(base64_image: str) -> dict:
        response = await client.chat.completions.create(
            model="gpt-4o",
            messages=[
                {
                    "role": "user",
                    "content": [
                        {
                            "type": "text", 
                            "text": "Extract items from this image of a shelf. Return JSON with 'items': list of {name, quantity, unit, location, category, confidence}. Category must be one of: fresh_food, preserved_food, tools, daily_consumption, pet, other."
                        },
                        {
                            "type": "image_url", 
                            "image_url": {"url": f"data:image/jpeg;base64,{base64_image}"}
                        }
                    ],
                }
            ],
            response_format={"type": "json_object"}
        )
        return json.loads(response.choices[0].message.content or "{}")

class SpeechToTextClient:
    @staticmethod
    async def transcribe(audio_file_path: str) -> str:
        with open(audio_file_path, "rb") as audio_file:
            transcript = await client.audio.transcriptions.create(
                model="whisper-1",
                file=audio_file
            )
        return transcript.text

class CommandParserClient:
    @staticmethod
    async def parse_intent(text: str) -> dict:
        prompt = f"""
        Extract the inventory intent from the user text: '{text}'.
        Return JSON with fields: 
        'action' (add, remove, query),
        'items' (list of {{name, quantity, location, unit}})
        """
        response = await client.chat.completions.create(
            model="gpt-4-turbo",
            messages=[{"role": "user", "content": prompt}],
            response_format={"type": "json_object"}
        )
        return json.loads(response.choices[0].message.content or "{}")

class QueryAssistantClient:
    @staticmethod
    async def format_query_response(prompt: str, inventory_data: list[dict]) -> str:
        sys_msg = "You are a helpful inventory assistant. Use the provided JSON inventory data to answer the user's question clearly and concisely."
        response = await client.chat.completions.create(
            model="gpt-4-turbo",
            messages=[
                {"role": "system", "content": sys_msg},
                {"role": "user", "content": f"Data: {json.dumps(inventory_data)}\n\nQuestion: {prompt}"}
            ]
        )
        return response.choices[0].message.content or ""
