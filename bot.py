

import os
import asyncio
from collections import defaultdict, deque

from telegram import Update
from telegram.ext import (
    Application,
    MessageHandler,
    CommandHandler,
    ContextTypes,
    filters,
)
from google import genai

# ===== SECURE API KEYS =====
BOT_TOKEN = os.getenv("9273087198:AAGbcfajYG7g0yDveSAEpRqnpkUUmwL8fc0")
GEMINI_API_KEY = os.getenv("AQ.Ab8RN6K5pYHCgaONC5ePhoC78QfOu6XR2IQl8BkNn20zR2yyzA")

if not BOT_TOKEN or not GEMINI_API_KEY:
    raise RuntimeError(
        "BOT_TOKEN or GEMINI_API_KEY environment variable missing!"
    )

# ===== AI SETTINGS =====
client = genai.Client(api_key=GEMINI_API_KEY)

MODEL = "gemini-2.5-flash"

SYSTEM_PROMPT = """
You are Reality, a friendly and intelligent AI assistant.
You talk naturally like ChatGPT.
You understand Hindi, Hinglish and English.
Answer clearly, helpfully and naturally.
Help with coding, studies, knowledge and conversations.
Keep replies suitable for a Telegram group.
Be conversational and remember context from recent messages.
"""

# Conversation history per chat and user
histories = defaultdict(lambda: deque(maxlen=12))


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "Hello! I am Reality AI 🤖\n\n"
        "Group mein mujhe tag karo ya mere message par reply karo.\n"
        "Main tumhare questions ka AI answer dunga!"
    )


async def ai_reply(update: Update, context: ContextTypes.DEFAULT_TYPE):
    message = update.message

    if not message or not message.text:
        return

    bot = await context.bot.get_me()

    # Group: respond only to mention or reply
    if message.chat.type in ("group", "supergroup"):

        is_tagged = (
            bot.username is not None
            and f"@{bot.username.lower()}" in message.text.lower()
        )

        is_reply = (
            message.reply_to_message is not None
            and message.reply_to_message.from_user is not None
            and message.reply_to_message.from_user.id == bot.id
        )

        if not is_tagged and not is_reply:
            return

    prompt = message.text

    # Remove bot mention
    if bot.username:
        prompt = prompt.replace(
            f"@{bot.username}", ""
        ).strip()

    if not prompt and message.reply_to_message:
        prompt = message.reply_to_message.text or ""

    if not prompt:
        await message.reply_text("Kuch pucho 😊")
        return

    key = (message.chat.id, message.from_user.id)
    history = histories[key]

    conversation = SYSTEM_PROMPT + "\n\n"

    for old_user, old_ai in history:
        conversation += (
            f"User: {old_user}\n"
            f"AI: {old_ai}\n"
        )

    conversation += f"User: {prompt}\nAI:"

    try:
        await context.bot.send_chat_action(
            chat_id=message.chat.id,
            action="typing"
        )

        response = await asyncio.to_thread(
            client.models.generate_content,
            model=MODEL,
            contents=conversation
        )

        answer = response.text

        if not answer:
            answer = "AI se response nahi mila, dobara try karo."

        history.append((prompt, answer))

        # Telegram message length limit
        for i in range(0, len(answer), 4000):
            await message.reply_text(answer[i:i + 4000])

    except Exception as e:
        print("AI ERROR:", repr(e))

        await message.reply_text(
            "AI service mein problem aa gayi 😕\n"
            "Thodi der baad try karo."
        )


def main():
    app = Application.builder().token(BOT_TOKEN).build()

    app.add_handler(CommandHandler("start", start))

    app.add_handler(
        MessageHandler(
            filters.TEXT & ~filters.COMMAND,
            ai_reply
        )
    )

    print("REALITY AI BOT ONLINE!")

    app.run_polling()


if __name__ == "__main__":
    main()
