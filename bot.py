"""
Telegram Secretary Bot
Receives messages via webhook → OpenAI LLM → responds
Tools: Home Assistant, email, reminders
"""

import os
import json
import logging
from datetime import datetime
from flask import Flask, request, jsonify
import requests

# ─── Config ────────────────────────────────────────────────────────────────────
BOT_TOKEN   = os.environ.get("BOT_TOKEN", "")
LLM_BASE    = os.environ.get("LLM_BASE", "https://api.openai.com/v1")
LLM_KEY     = os.environ.get("LLM_KEY", "")
LLM_MODEL   = os.environ.get("LLM_MODEL", "gpt-4o-mini")
HA_URL      = os.environ.get("HA_URL", "http://homeassistant.local:8123")
HA_TOKEN    = os.environ.get("HA_TOKEN", "")
SYSTEM_PROMPT = os.environ.get("SYSTEM_PROMPT", """You are Paul's secretary bot. Be helpful, concise, and friendly. Paul is based in Ireland. He has a partner named Sonu and uses Home Assistant for smart home control. Keep responses short and practical.""")

API_BASE = f"https://api.telegram.org/bot{BOT_TOKEN}"

app = Flask(__name__)
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# ─── Telegram helpers ──────────────────────────────────────────────────────────
def send_message(chat_id: int, text: str, parse_mode="Markdown"):
    url = f"{API_BASE}/sendMessage"
    payload = {"chat_id": chat_id, "text": text, "parse_mode": parse_mode}
    r = requests.post(url, json=payload)
    return r.json()

def get_me():
    return requests.get(f"{API_BASE}/getMe").json()

# ─── LLM ────────────────────────────────────────────────────────────────────────
def ask_llm(user_message: str, history: list = None) -> str:
    messages = [{"role": "system", "content": SYSTEM_PROMPT}]
    if history:
        messages.extend(history)
    messages.append({"role": "user", "content": user_message})

    headers = {"Authorization": f"Bearer {LLM_KEY}"}
    payload = {
        "model": LLM_MODEL,
        "messages": messages,
        "temperature": 0.7,
        "max_tokens": 500,
    }

    try:
        r = requests.post(
            f"{LLM_BASE}/chat/completions",
            headers=headers,
            json=payload,
            timeout=30,
        )
        r.raise_for_status()
        return r.json()["choices"][0]["message"]["content"]
    except Exception as e:
        logger.error(f"LLM error: {e}")
        return "Sorry, I had trouble reaching my brain. Try again in a moment."

# ─── Tools ─────────────────────────────────────────────────────────────────────
def ha_call(service: str, entity_id: str = None, **kwargs):
    """Call a Home Assistant service."""
    domain = service.split(".")[0]
    data = kwargs
    if entity_id:
        data["entity_id"] = entity_id
    url = f"{HA_URL}/api/services/{domain}/{service.split('.')[1]}"
    headers = {"Authorization": f"Bearer {HA_TOKEN}"}
    return requests.post(url, headers=headers, json=data, timeout=10)

def ha_get_states(entity_id: str = None):
    """Get Home Assistant entity state(s)."""
    url = f"{HA_URL}/api/states"
    if entity_id:
        url += f"/{entity_id}"
    headers = {"Authorization": f"Bearer {HA_TOKEN}"}
    r = requests.get(url, headers=headers, timeout=10)
    return r.json() if r.status_code == 200 else None

# ─── Routes ───────────────────────────────────────────────────────────────────
@app.route(f"/webhook/{BOT_TOKEN}", methods=["POST"])
def webhook():
    update = request.get_json()
    logger.info(f"Update: {json.dumps(update, indent=2)}")

    if "message" not in update:
        return jsonify({"ok": True})

    msg    = update["message"]
    chat   = msg["chat"]
    text   = msg.get("text", "")
    chat_id = chat["id"]

    # Echo /help immediately for now
    if text.lower() in ("/help", "/start"):
        send_message(chat_id, "👋 Hi! I'm your secretary bot. Ask me anything.")
        return jsonify({"ok": True})

    if text.startswith("/"):
        send_message(chat_id, "Unknown command. Type a message and I'll respond.")
        return jsonify({"ok": True})

    # Route to LLM
    reply = ask_llm(text)
    send_message(chat_id, reply)
    return jsonify({"ok": True})

@app.route("/health")
def health():
    me = get_me()
    return jsonify({
        "status": "ok",
        "bot": me.get("result", {}).get("username", "unknown"),
        "time": datetime.utcnow().isoformat(),
    })

# ─── CLI commands (run standalone) ───────────────────────────────────────────
def set_webhook(url: str):
    r = requests.get(f"{API_BASE}/setWebhook?url={url}")
    print(r.json())

def get_updates():
    r = requests.get(f"{API_BASE}/getUpdates")
    print(json.dumps(r.json(), indent=2))

if __name__ == "__main__":
    import sys
    if len(sys.argv) > 1:
        if sys.argv[1] == "set-webhook":
            set_webhook(sys.argv[2])
        elif sys.argv[1] == "get-updates":
            get_updates()
        else:
            print("Usage: python bot.py set-webhook <url> | get-updates")
    else:
        port = int(os.environ.get("PORT", 5000))
        app.run(host="0.0.0.0", port=port)