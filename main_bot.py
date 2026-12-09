import os
import logging
from telegram import Update
from telegram.ext import ApplicationBuilder, CommandHandler, MessageHandler, filters, ContextTypes
from database import Database
from gemini_client import GeminiClient

logging.basicConfig(level=logging.INFO)

class PromptBot:
    def __init__(self, db: Database, llm: GeminiClient):
        self.db = db
        self.llm = llm

    async def start(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        await update.message.reply_text("👋 Bot is live! Type anything to generate a prompt.")

    async def handle_message(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        query = update.message.text.strip()
        msg = await update.message.reply_text("🔄 Generating...")

        try:
            domain = self.db.detect_domain(query)
            template = self.db.get_prompt_templates(domain)[0]
            
            # Generate synchronously (it's fast enough)
            prompt = self.llm.generate_prompt(template["prompt_structure"], {"task": query, "domain": domain})
            
            await context.bot.edit_message_text(chat_id=update.effective_chat.id, message_id=msg.message_id, text=prompt)
        except Exception as e:
            await context.bot.edit_message_text(chat_id=update.effective_chat.id, message_id=msg.message_id, text=f"❌ Error: {e}")

if __name__ == "__main__":
    from dotenv import load_dotenv
    load_dotenv()
    
    bot = PromptBot(Database(), GeminiClient())
    app = ApplicationBuilder().token(os.getenv("TELEGRAM_BOT_TOKEN")).build()
    app.add_handler(CommandHandler("start", bot.start))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, bot.handle_message))
    app.run_polling()
