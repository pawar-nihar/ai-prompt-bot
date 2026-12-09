import os
import asyncio
import logging
import traceback
from telegram import Update
from telegram.error import Conflict, NetworkError, TimedOut
from telegram.ext import (
    ApplicationBuilder,
    CommandHandler,
    ContextTypes,
    MessageHandler,
    filters,
)
from database import Database
from gemini_client import GeminiClient

logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO,
)
logger = logging.getLogger(__name__)
# httpx logs every request URL, which contains your bot token. Keep it out of the logs.
logging.getLogger("httpx").setLevel(logging.WARNING)
logging.getLogger("httpcore").setLevel(logging.WARNING)

MAX_LEN = 3900  # Telegram limit is 4096 chars


async def error_handler(update: object, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Global error handler: logs the REAL exception with traceback."""
    err = context.error

    # Two copies of the bot polling at once (e.g. old + new Render deploy, or a local run)
    if isinstance(err, Conflict):
        logger.error(
            "CONFLICT: another instance is polling with the same bot token. "
            "Stop every other copy (local PC, old Render service) and keep only one."
        )
        return

    # Temporary network hiccups: library retries automatically
    if isinstance(err, (NetworkError, TimedOut)):
        logger.warning("Network issue (will retry): %s", err)
        return

    tb = "".join(traceback.format_exception(None, err, err.__traceback__))
    logger.error("Unhandled exception:\n%s", tb)

    if isinstance(update, Update) and update.effective_chat:
        try:
            await context.bot.send_message(
                chat_id=update.effective_chat.id,
                text="⚠️ Something went wrong. Please try again.",
            )
        except Exception:
            logger.exception("Could not notify user about the error")


class PromptBot:
    def __init__(self, db: Database, llm: GeminiClient):
        self.db = db
        self.llm = llm

    async def start(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        await update.message.reply_text(
            "👋 Welcome! Type anything to generate a premium prompt."
        )

    async def handle_message(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        if not update.message or not update.message.text:
            return

        query = update.message.text.strip()
        msg = await update.message.reply_text("🔄 Generating...")
        chat_id = update.effective_chat.id

        try:
            domain = self.db.detect_domain(query)
            templates = self.db.get_prompt_templates(domain)
            if not templates:
                raise ValueError(f"No prompt template found for domain '{domain}'")
            template = templates[0]

            context_vars = {
                "task": query,
                "topic": query,
                "audience": "professionals",
                "domain": domain,
            }
            # generate_prompt is a blocking (sync) call -> run it in a worker thread
            prompt = await asyncio.to_thread(
                self.llm.generate_prompt, template["prompt_structure"], context_vars
            )
            prompt = str(prompt)[:MAX_LEN]

            # Plain text first: no Markdown parsing = no "can't parse entities" errors
            await context.bot.edit_message_text(
                chat_id=chat_id,
                message_id=msg.message_id,
                text=f"✨ Premium Prompt:\n\n{prompt}",
            )
        except Exception as e:
            logger.exception("handle_message failed")
            try:
                await context.bot.edit_message_text(
                    chat_id=chat_id,
                    message_id=msg.message_id,
                    text=f"❌ Error: {str(e)[:500]}",
                )
            except Exception:
                logger.exception("Could not edit the error message")


def main():
    # strip stray spaces, newlines or quotes that often sneak in when pasting
    token = (os.getenv("TELEGRAM_BOT_TOKEN") or "").strip().strip("\"'")
    if not token:
        logger.error("TELEGRAM_BOT_TOKEN is missing!")
        return

    bot = PromptBot(Database(), GeminiClient())
    app = ApplicationBuilder().token(token).build()

    app.add_handler(CommandHandler("start", bot.start))
    app.add_handler(
        MessageHandler(filters.TEXT & ~filters.COMMAND, bot.handle_message)
    )
    app.add_error_handler(error_handler)

    logger.info("🤖 Bot polling started...")
    # stop_signals=None -> works even if start.py runs the bot in a non-main thread
    # drop_pending_updates=True -> ignores messages that piled up while it was down
    app.run_polling(drop_pending_updates=True, stop_signals=None)


if __name__ == "__main__":
    main()
