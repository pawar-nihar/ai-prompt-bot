import os
import logging
from telegram.ext import ApplicationBuilder, CommandHandler, MessageHandler, filters
from database import Database
from gemini_client import GeminiClient

# Setup logging
logging.basicConfig(format='%(asctime)s - %(name)s - %(levelname)s - %(message)s', level=logging.INFO)
logger = logging.getLogger(__name__)

class PromptBot:
    def __init__(self, db: Database, llm: GeminiClient):
        self.db = db
        self.llm = llm

    async def start(self, update, context):
        await update.message.reply_text("👋 Welcome! Type anything to generate a premium prompt.")

    async def handle_message(self, update, context):
        if not update.message or not update.message.text: return
        query = update.message.text.strip()
        msg = await update.message.reply_text("🔄 Generating...")

        try:
            domain = self.db.detect_domain(query)
            template = self.db.get_prompt_templates(domain)[0]
            context_vars = {"task": query, "topic": query, "audience": "professionals"}
            
            prompt = await self.llm.generate_prompt(template["prompt_structure"], context_vars)
            
            await context.bot.edit_message_text(
                chat_id=update.effective_chat.id, 
                message_id=msg.message_id, 
                text=f"✨ *Premium Prompt:*\n\n```text\n{prompt}\n```", 
                parse_mode='Markdown'
            )
        except Exception as e:
            await context.bot.edit_message_text(
                chat_id=update.effective_chat.id, 
                message_id=msg.message_id, 
                text=f"❌ Error: {e}"
            )

def main():
    """This function MUST be here for start.py to work"""
    token = os.getenv("TELEGRAM_BOT_TOKEN")
    if not token:
        print("❌ TELEGRAM_BOT_TOKEN is missing!")
        return
    
    bot = PromptBot(Database(), GeminiClient())
    app = ApplicationBuilder().token(token).build()
    
    app.add_handler(CommandHandler("start", bot.start))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, bot.handle_message))
    
    print("🤖 Bot polling started...")
    app.run_polling()

if __name__ == "__main__":
    main()
