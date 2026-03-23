from src.db.models import ItemCategory
from src.services.ai_clients import client

class CategoryResolver:
    def __init__(self):
        self.cache: dict[str, ItemCategory] = {}

    async def resolve(self, item_name: str) -> ItemCategory:
        lower_name = item_name.lower()
        if lower_name in self.cache:
            return self.cache[lower_name]

        # Use an LLM to categorize new items dynamically
        prompt = f"Categorize the item '{item_name}' exactly as one of the following: fresh_food, preserved_food, tools, daily_consumption, pet. If it doesn't fit, output 'other'. Return strictly the label."
        try:
            response = await client.chat.completions.create(
                model="gpt-3.5-turbo",
                messages=[{"role": "user", "content": prompt}]
            )
            
            category_str = (response.choices[0].message.content or "other").strip().lower()
            category = ItemCategory(category_str)
        except Exception:
            # Fallback for API failure or validation error
            category = ItemCategory.other

        self.cache[lower_name] = category
        return category

# Singleton instance
category_resolver = CategoryResolver()
