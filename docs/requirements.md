# Household Inventory Assistant — Requirements & Design

## 1. Overview
Create a private, single-user assistant that sits behind Telegram. Edward can photograph pantry/cabinet shelves or send quick voice updates, and the system keeps a structured inventory (with pricing and categories) in a local database. Later we can sync/export to Google Drive or an accounting stack, so the design must stay modular.

## 2. Goals & Non-goals
- **Goals**
  - Multimodal ingestion (image + voice) from Telegram.
  - Reliable structured inventory with `{name, quantity, location, expiration_date, price?, category}`.
  - Easy retrieval via Telegram commands/queries.
  - Daily proactive warnings for items nearing expiration.
  - Provider-agnostic AI layer for speech, vision, and command/query parsing.
- **Non-goals (MVP)**
  - Multi-user auth or sharing.
  - Native mobile/desktop frontends.
  - Real-time sync with accounting tools (export hooks only).

## 3. User Stories
1. **Capture via photos** — As a user I send cabinet photos; the bot extracts items, infers/asks for location if missing, and updates the inventory.
2. **Update via photo or voice** — As a user I report additions/consumptions (voice or photo), and the bot adjusts counts accordingly.
3. **Query inventory** — As a user I can ask for the full inventory, filter by location/category, or make natural-language queries (e.g., “what pet supplies do I have left?”).
4. **Expiration alerts** — As a user I receive a daily summary of items whose expiration date is within the next N days (default 15; configurable later) so nothing spoils unnoticed.

## 4. Functional Requirements
### 4.1 Telegram Interface
- Receive all updates via a single Telegram bot/webhook.
- Validate incoming webhooks using an `ALLOWED_USER_IDS` allowlist and Telegram's `secret_token` to drop unauthorized requests.
- Ensure idempotency by immediately returning a `200 OK` acknowledgment to the webhook, processing the AI operations asynchronously (e.g., via `asyncio.create_task()`) to avoid Telegram retrying long requests.
- Commands (initial set):
  - `/inventory` → table/summary of all items (paginated if needed).
  - `/location <name>` → items in a specific location.
  - `/category <name>` → category filter.
  - `/help` → usage cheatsheet.
- Free-form messages routed to the Query Assistant client for natural-language queries when commands don’t match.

### 4.2 Image Ingestion
1. Accept photo attachments.
2. Preprocess (resize, deduplicate) and forward to `VisionClient`.
3. Vision pipeline returns candidate `{item, quantity?, location?, category?, confidence}`.
4. If the model supplies a category with confidence ≥ threshold, trust it; otherwise ask the `CategoryResolver` (name→category lookup + AI classifier) to label the item based on its name. Only if the classifier is unsure do we prompt the user.
5. If location confidence < threshold or missing, the bot prompts the user (inline reply) before committing the update.
6. Apply reconciliation rules (merge duplicate detections, cap improbable quantities, allow manual overrides).
7. Persist changes and send a confirmation summary back to Telegram.

### 4.3 Voice Ingestion
1. Accept Telegram voice note/audio file.
2. `SpeechToTextClient` (default: OpenAI Whisper) transcribes audio.
3. `CommandParserClient` (LLM) interprets instructions expecting grammar like `add/remove <quantity?> <item> to/from <place>` but tolerant to natural phrasing.
4. Parser outputs structured operations; invalid/ambiguous cases trigger a clarification prompt.
5. For each item, the `CategoryResolver` assigns a category from the existing name→category map, falling back to the classifier if it’s a new name. If still unknown, we ask the user.
6. Inventory service applies operations, logs the change, and replies with results.

### 4.4 Inventory Queries
- Deterministic queries for explicit commands.
- `QueryAssistantClient` handles natural-language prompts by translating them into repository filters.
- Results formatted for Telegram (bullet lists, totals, optional confidence notes if AI filled gaps).

### 4.5 Expiration Notifications
- Daily scheduler (e.g., APScheduler + persistent job state) runs at a configurable time (converted from UTC to default PST morning) and fetches items with `days_until_expiration <= threshold` (starting at 15).
- Notification groups items by category/location and is sent as a single Telegram message each day. Threshold list becomes configurable later.
- `last_notified_at` on the `items` table is checked and updated each run to reliably prevent duplicate consecutive notifications.

### 4.6 Export / Future Accounting Integration
- Provide an exporter interface capable of pushing snapshots to Google Docs/Sheets later.
- MVP: CLI/command to dump inventory as CSV/JSON for manual uploads.

## 5. Data Model (SQLite)
```
items (
    id INTEGER PRIMARY KEY,
    name TEXT NOT NULL,
    quantity REAL NOT NULL DEFAULT 0,
    unit TEXT,
    location TEXT NOT NULL,
    expiration_date DATE,
    price_cents INTEGER,
    category TEXT NOT NULL,   -- enum: fresh_food, preserved_food, tools, daily_consumption, pet
    notes TEXT,
    last_notified_at DATETIME,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP
)
```
- `category` stored as a controlled vocabulary; validation enforces allowed values but leaves room for future additions. Assignment is derived from the item name via the CategoryResolver, which first checks the cached map and only asks an AI classifier (or the user) when the pair has never been seen.
- `price_cents` optional; kept in cents to avoid floating errors.
- **Timezones**: All `DATETIME` and `DATE` columns (like `expiration_date` and `last_notified_at`) must be consistently stored in UTC.
- Consider supplementary tables later (audit log, reminders sent, export queue).

## 6. Architecture Components
1. **Telegram Webhook Server (FastAPI)** — routes updates, ensures idempotency, handles auth token.
2. **AI Provider Abstractions**
   - `VisionClient` (default: OpenAI GPT-4.1 Vision)
   - `SpeechToTextClient` (default: OpenAI Whisper)
   - `CommandParserClient` (default: GPT-4.1 text mode)
   - `QueryAssistantClient` (default: GPT-4.1)
   Each implements a shared interface and is registered via dependency injection so providers are swappable.
3. **CategoryResolver** — maintains the name→category map, caches past classifications, and calls an AI classifier when a new name appears. Provides deterministic fallbacks and user prompts when confidence is low.
4. **Inventory Service** — orchestrates validation, conflict detection, persistence, and emits domain events.
5. **Persistence Layer** — SQLAlchemy or equivalent ORM; repository pattern for unit-testable database interactions.
6. **Scheduler** — APScheduler or cron-based worker that runs daily expiration checks.
7. **Exporter Module** — creates CSV/JSON; later will talk to Google Drive API.

## 7. Tooling & Testing
- **Stack**: Python 3.12, FastAPI, SQLAlchemy, APScheduler, httpx for Telegram, OpenAI SDK.
- **Tooling**: `uv`/`poetry` for deps, `ruff` for lint, `pytest` for tests, `pre-commit` hooks.
- **Scripts**: `scripts/run_checks.sh` executes lint + tests; CI ready.
- **Tests**:
  - Unit tests for command parser grammar, inventory service rules, scheduler logic.
  - Integration tests for webhook endpoints w/ mocked AI clients.
  - Snapshot tests for Telegram response formatting.

## 8. Configuration
- `.env` or config file for Telegram token, OpenAI keys, default expiry window, timezone, and provider selections.
- Provider abstraction allows future suppliers (Anthropic, local YOLO, etc.).

## 9. Open Items / Future Enhancements
- Automatic OCR of price tags/receipts to populate `price_cents`.
- Google Drive exporter implementation.
- Multi-turn clarification UI for low-confidence detections.
- Inventory reconciliation dashboards.
- Accounting app integration once requirements surface.
