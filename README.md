# Paul's Secretary Bot

Telegram bot powered by an LLM — acts as a personal secretary.

## Deploy to Railway

1. Push `secretary-bot/` to a GitHub repo
2. Connect to Railway → deploy from the repo
3. Set env vars in Railway dashboard:
   - `BOT_TOKEN` (required)
   - `LLM_KEY` (required — OpenAI API key)
   - `LLM_BASE` (default: `https://api.openai.com/v1`)
   - `LLM_MODEL` (default: `gpt-4o-mini`)
   - `HA_URL` (optional — Home Assistant URL)
   - `HA_TOKEN` (optional — HA long-lived access token)
4. Railway uses the `Dockerfile` to build (Python 3.11-slim + gunicorn)
5. Register webhook after deploy:
   ```bash
   curl "https://api.telegram.org/bot<BOT_TOKEN>/setWebhook?url=https://<app>.up.railway.app/webhook/<BOT_TOKEN>"
   ```
6. DM the bot on Telegram

## Local dev

```bash
cd secretary-bot
cp .env.example .env
# fill in BOT_TOKEN and LLM_KEY
pip install -r requirements.txt
python bot.py
```

## Bot token

Create via **@BotFather** on Telegram → `/newbot`

## Adding tools

Tools (Home Assistant, email, etc.) can be wired into `ask_llm()` in `bot.py`.