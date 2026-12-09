import os
import re
import html
import asyncio
import logging
import traceback
from telegram import InlineKeyboardButton, InlineKeyboardMarkup, Update
from telegram.constants import ParseMode
from telegram.error import BadRequest, Conflict, NetworkError, TimedOut
from telegram.ext import (
    ApplicationBuilder,
    CallbackQueryHandler,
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

MAX_PROMPT_CHARS = 3300      # prompt text kept before escaping
MAX_TELEGRAM_CHARS = 4000    # hard Telegram limit is 4096 (HTML tags included)
MAX_QUERY_CHARS = 2000
GEMINI_TIMEOUT = 60          # seconds
MAX_REMEMBERED = 30          # remembered requests per chat (for the Regenerate button)

REGEN_KEYBOARD = InlineKeyboardMarkup(
    [[InlineKeyboardButton("🔄 Regenerate", callback_data="regen")]]
)

WELCOME = (
    "👋 Welcome! Tell me what you want in a few words and I will turn it into a "
    "premium, ready-to-paste AI prompt.\n\n"
    "Examples:\n"
    "• a presentation about renewable energy\n"
    "• python script to rename files\n"
    "• instagram reel ideas for my spice brand\n\n"
    "Tap the prompt box to copy it, or press 🔄 Regenerate for a new version."
)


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


def format_reply(label: str, prompt: str) -> str:
    """HTML message with the prompt inside a tap-to-copy <pre> block, always < 4000 chars."""
    prompt = prompt.strip()[:MAX_PROMPT_CHARS]

    def build(p: str) -> str:
        return (
            f"✨ <b>Premium Prompt</b> · {html.escape(label, quote=False)}\n\n"
            f"<pre>{html.escape(p, quote=False)}</pre>\n\n"
            "👆 Tap the box to copy it."
        )

    text = build(prompt)
    # escaping & < > makes text longer, so shrink until it fits
    while len(text) > MAX_TELEGRAM_CHARS and prompt:
        prompt = prompt[: int(len(prompt) * 0.9)]
        text = build(prompt)
    return text


def friendly_error(e: Exception) -> str:
    if isinstance(e, (asyncio.TimeoutError, TimeoutError)):
        return "The AI took too long to answer. Please press Regenerate."
    msg = str(e).strip() or e.__class__.__name__
    return f"Could not generate the prompt: {msg[:300]}"


class PromptBot:
    def __init__(self, db: Database, llm: GeminiClient):
        self.db = db
        self.llm = llm

    # ---------- helpers ----------

    async def _edit(self, context, chat_id, message_id, text, html_mode=False, kb=None):
        try:
            await context.bot.edit_message_text(
                chat_id=chat_id,
                message_id=message_id,
                text=text,
                parse_mode=ParseMode.HTML if html_mode else None,
                reply_markup=kb,
            )
        except BadRequest as e:
            if "not modified" in str(e).lower():
                return
            if html_mode:
                # HTML was rejected for some reason: resend as plain text
                plain = html.unescape(re.sub(r"<[^>]+>", "", text))
                await context.bot.edit_message_text(
                    chat_id=chat_id,
                    message_id=message_id,
                    text=plain[:MAX_TELEGRAM_CHARS],
                    reply_markup=kb,
                )
            else:
                raise

    async def _build_prompt(self, query: str):
        domain = self.db.detect_domain(query)
        label = self.db.get_domain_label(domain)
        templates = self.db.get_prompt_templates(domain)
        if not templates:
            raise ValueError(f"No prompt template found for '{domain}'")

        context_vars = {
            "task": query,
            "topic": query,
            "audience": "the user's intended audience",
            "domain": domain,
            "domain_label": label,
        }
        # generate_prompt is blocking, so run it in a worker thread with a time limit
        prompt = await asyncio.wait_for(
            asyncio.to_thread(
                self.llm.generate_prompt, templates[0]["prompt_structure"], context_vars
            ),
            timeout=GEMINI_TIMEOUT,
        )
        return label, str(prompt)

    async def _generate_and_show(self, context, chat_id, message_id, query):
        try:
            label, prompt = await self._build_prompt(query)
            await self._edit(
                context, chat_id, message_id,
                format_reply(label, prompt), html_mode=True, kb=REGEN_KEYBOARD,
            )
        except Exception as e:
            logger.exception("Prompt generation failed")
            try:
                await self._edit(
                    context, chat_id, message_id,
                    f"❌ {friendly_error(e)}", kb=REGEN_KEYBOARD,
                )
            except Exception:
                logger.exception("Could not show the error message")

    # ---------- handlers ----------

    async def start(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        if update.message:
            await update.message.reply_text(WELCOME)

    async def handle_message(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        if not update.message or not update.message.text:
            return

        query = update.message.text.strip()
        if not query:
            return
        if len(query) > MAX_QUERY_CHARS:
            await update.message.reply_text(
                f"Your message is too long. Please keep it under {MAX_QUERY_CHARS} characters."
            )
            return

        msg = await update.message.reply_text("🔄 Generating...")

        # remember the request so the Regenerate button can reuse it
        remembered = context.chat_data.setdefault("queries", {})
        remembered[msg.message_id] = query
        while len(remembered) > MAX_REMEMBERED:
            remembered.pop(next(iter(remembered)))

        await self._generate_and_show(
            context, update.effective_chat.id, msg.message_id, query
        )

    async def regenerate(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        q = update.callback_query
        if not q or not q.message:
            return

        chat_id = q.message.chat.id
        message_id = q.message.message_id
        original = context.chat_data.get("queries", {}).get(message_id)
        if not original:
            await q.answer(
                "This request has expired. Please send it again.", show_alert=True
            )
            return

        busy = context.chat_data.setdefault("busy", set())
        if message_id in busy:
            await q.answer("Already generating...")
            return

        busy.add(message_id)
        try:
            await q.answer("Regenerating...")
            await self._edit(context, chat_id, message_id, "🔄 Regenerating...")
            await self._generate_and_show(context, chat_id, message_id, original)
        finally:
            busy.discard(message_id)


def main():
    # strip stray spaces, newlines or quotes that often sneak in when pasting
    token = (os.getenv("TELEGRAM_BOT_TOKEN") or "").strip().strip("\"'")
    if not token:
        logger.error("TELEGRAM_BOT_TOKEN is missing!")
        return

    bot = PromptBot(Database(), GeminiClient())
    app = ApplicationBuilder().token(token).build()

    app.add_handler(CommandHandler(["start", "help"], bot.start))
    app.add_handler(CallbackQueryHandler(bot.regenerate, pattern="^regen$"))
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
