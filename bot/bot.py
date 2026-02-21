import asyncio
import os

from dotenv import load_dotenv
from telegram import InlineKeyboardButton, InlineKeyboardMarkup, Update, WebAppInfo
from telegram.ext import Application, CommandHandler, ContextTypes

load_dotenv()

BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN", "").strip()
MINIAPP_URL = os.getenv("MINIAPP_URL", "").strip()


def _is_placeholder(value: str) -> bool:
    return (not value) or value.startswith("your_")


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if _is_placeholder(MINIAPP_URL):
        await update.message.reply_text("MINIAPP_URL не заполнен в .env")
        return

    keyboard = [[InlineKeyboardButton("Open Trade Journal", web_app=WebAppInfo(url=MINIAPP_URL))]]

    await update.message.reply_text(
        "Открой мини-приложение:",
        reply_markup=InlineKeyboardMarkup(keyboard),
    )


async def main() -> None:
    if _is_placeholder(BOT_TOKEN):
        raise RuntimeError("TELEGRAM_BOT_TOKEN не заполнен в .env")

    app = Application.builder().token(BOT_TOKEN).build()
    app.add_handler(CommandHandler("start", start))

    await app.initialize()
    await app.start()
    await app.updater.start_polling()

    try:
        while True:
            await asyncio.sleep(3600)
    finally:
        await app.updater.stop()
        await app.stop()
        await app.shutdown()


if __name__ == "__main__":
    asyncio.run(main())
