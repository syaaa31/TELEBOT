import os
from flask import Flask, request
import requests
from openai import OpenAI

app = Flask(__name__)

# 🔑 Bot token & Groq API key from environment variables
TOKEN = os.getenv("BOT_TOKEN")
GROQ_API_KEY = os.getenv("GROQ_API_KEY")
TELEGRAM_API_URL = f"https://api.telegram.org/bot{TOKEN}/sendMessage"

# 🧠 Initialize Groq client
client = OpenAI(
    api_key=GROQ_API_KEY,
    base_url="https://api.groq.com/openai/v1"
)

# 📄 Load notes file
try:
    with open("notes.txt", "r", encoding="utf-8") as f:
        notes_text = f.read()
except FileNotFoundError:
    notes_text = "⚠️ Notes file not found. Please upload notes.txt."


@app.route("/")
def home():
    return "Bot is running!", 200


@app.route(f"/webhook/{TOKEN}", methods=["POST"])
def webhook():
    data = request.get_json()

    # 1. Filter out non-text updates (voice, stickers, system messages)
    if not data or "message" not in data or "text" not in data["message"]:
        return "ok", 200

    chat_id = data["message"]["chat"]["id"]
    text = data["message"]["text"]

    # 2. Query Groq API with updated active model
    try:
        response = client.chat.completions.create(
            model="openai/gpt-oss-20b",
            messages=[
                {
                    "role": "system", 
                    "content": f"You are a helpful digital trainer. Use the notes below to answer questions accurately:\n\n{notes_text}"
                },
                {"role": "user", "content": text}
            ]
        )
        reply = response.choices[0].message.content

    except Exception as e:
        print(f"Groq API Error: {e}")
        reply = "Sorry, I ran into an internal error while processing your request."

    # 3. Send response back to Telegram
    payload = {
        "chat_id": chat_id,
        "text": reply
    }
    requests.post(TELEGRAM_API_URL, json=payload)

    return "ok", 200


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)))
