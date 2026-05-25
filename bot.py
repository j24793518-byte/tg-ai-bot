import os
import logging
from anthropic import Anthropic
from telegram import Update
from telegram.ext import Application, CommandHandler, MessageHandler, filters, ContextTypes

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

client = Anthropic()
histories = {}

SYSTEM_PROMPT = """你是一個聰明實用的 AI 助理。
- 預設用繁體中文回答（用戶用英文問就用英文回）
- 回答要簡潔有用，不廢話
- 可以分析資訊、回答問題、提供建議、幫忙寫東西
- 記得對話脈絡，給出連貫的回答"""


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "👋 你好！我是你的 AI 助理（由 Claude 驅動）\n\n"
        "直接傳訊息給我就可以對話，我會記住我們的對話內容。\n\n"
        "指令：\n"
        "/clear — 清除對話記錄，重新開始"
    )


async def clear(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat_id = update.effective_chat.id
    histories[chat_id] = []
    await update.message.reply_text("✅ 對話記錄已清除，可以重新開始了。")


async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat_id = update.effective_chat.id
    user_msg = update.message.text

    if chat_id not in histories:
        histories[chat_id] = []

    histories[chat_id].append({"role": "user", "content": user_msg})
    histories[chat_id] = histories[chat_id][-20:]

    await context.bot.send_chat_action(chat_id=chat_id, action="typing")

    try:
        response = client.messages.create(
            model="claude-haiku-4-5-20251001",
            max_tokens=1024,
            system=SYSTEM_PROMPT,
            messages=histories[chat_id],
        )
        reply = response.content[0].text
    except Exception as e:
        logger.error(f"Claude API error: {e}")
        reply = "⚠️ 發生錯誤，請稍後再試。"

    histories[chat_id].append({"role": "assistant", "content": reply})
    await update.message.reply_text(reply)


def main():
    token = os.environ["TELEGRAM_BOT_TOKEN"]
    app = Application.builder().token(token).build()

    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("clear", clear))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))

    logger.info("Bot started.")
    app.run_polling(drop_pending_updates=True)


if __name__ == "__main__":
    main()
