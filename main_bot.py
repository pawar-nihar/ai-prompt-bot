import os
import logging
from telegram import Update, InlineKeyboardMarkup, InlineKeyboardButton
from telegram.ext import (
    ApplicationBuilder, CommandHandler, MessageHandler, filters, ContextTypes
)
from database import Database
from gemini_client import GeminiClient

# Setup logging
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)
logger = logging.getLogger(__name__)

class PromptBot:
    def __init__(self, db: Database, llm: GeminiClient):
        self.db = db
        self.llm = llm

    async def start(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle /start command"""
        user_id = update.effective_user.id
        self.db.setup_user(user_id, update.effective_user.username)

        welcome_text = (
            "👋 *Welcome to AI Prompt Generator!*\n\n"
            "I'm trained on 500+ expert prompt templates from McKinsey, Google, OpenAI, and more.\n\n"
            "To get a premium prompt, just tell me what you need!\n\n"
            "💡 *Example:* \"Generate a prompt for creating a PPT about AI trends for executives\"\n\n"
            "🚀 *Commands:*\n"
            "/templates - See available template types\n"
            "/help - Get help"
        )
        await update.message.reply_text(welcome_text, parse_mode='Markdown')

    async def help_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle /help command"""
        help_text = (
            "🤖 *Prompt Bot Help*\n\n"
            "Simply type what you want a prompt for! For example:\n"
            "• _\"Create a marketing strategy for a SaaS startup\"_\n"
            "• _\"Write a Python code review script\"_\n"
            "• _\"Design a presentation about blockchain\"_\n\n"
            "I automatically structure your request using the proven R-C-T-F-S-C-Q expert framework."
        )
        await update.message.reply_text(help_text, parse_mode='Markdown')

    async def templates(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Show available template categories"""
        categories = (
            "📊 *Available Template Categories (500+ total)*:\n\n"
            "1. Content & Copywriting (Blogs, PPTs, SEO)\n"
            "2. Marketing & Growth (Briefs, Campaigns)\n"
            "3. Product Management (PRDs, Story Maps)\n"
            "4. Software Engineering (System Design, Code Review)\n"
            "5. AI/ML Engineering (Agents, Evals, Prompts)\n\n"
            "Just type your request for any category!"
        )
        await update.message.reply_text(categories, parse_mode='Markdown')

    async def handle_message(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle user's prompt request and generate instantly"""
        if not update.message or not update.message.text:
            return

        user_id = update.effective_user.id
        query = update.message.text.strip()

        logger.info(f"Received query from {user_id}: {query}")

        # Let the user know it's working on it
        status_msg = await update.message.reply_text("🔄 Crafting your premium prompt using expert templates...")

        try:
            # 1. Detect domain and pick template
            domain = self.db.detect_domain(query)
            templates = self.db.get_prompt_templates(domain)
            best_template = templates[0]

            # 2. Build context variables with comprehensive fallbacks
            context_vars = {
                "task": query,
                "topic": query,
                "feature": query,
                "system": query,
                "audience": "professionals and stakeholders",
                "length": "comprehensive",
                "intent": "clear, actionable, and rigorous",
                "goal": "achieve high success and conversion",
                "domain": domain,
                "format": "structured markdown",
                "tone": "professional, authoritative, and precise",
                "wordcount": "flexible and thorough",
                "keywords": query,
                "hook": "Compelling industry-standard opening",
                "date": "2026",
                "scale": "enterprise scale (100k+ users)",
                "tech": "modern robust tech stack",
                "budget": "optimized",
                "timeline": "90 days",
                "failure_mode": "graceful degradation and high availability"
            }

            # 3. Generate via Gemini
            prompt = await self.llm.generate_prompt(best_template["prompt_structure"], context_vars)

            # 4. Save feedback log safely
            try:
                self.db.store_user_feedback(user_id, prompt, "generated", str(context_vars))
            except Exception as db_err:
                logger.warning(f"Could not log feedback: {db_err}")

            # 5. Delete status message and send final prompt
            await context.bot.delete_message(chat_id=update.effective_chat.id, message_id=status_msg.message_id)

            response_text = (
                f"✨ *Premium Prompt Generated!*\n\n"
                f"📂 *Category:* {domain.replace('_', ' ').title()}\n"
                f"📋 *Template:* {best_template['name']}\n\n"
                f"```text\n{prompt}\n```\n\n"
                f"💡 Copy this and paste it into ChatGPT, Claude, or Gemini!"
            )

            await update.message.reply_text(response_text, parse_mode='Markdown')

        except Exception as e:
            logger.error(f"Generation error: {e}")
            await context.bot.edit_message_text(
                chat_id=update.effective_chat.id,
                message_id=status_msg.message_id,
                text="❌ Oops! Something went wrong generating your prompt. Please check your Gemini API key in Render."
            )

def main():
    """Run the bot"""
    from dotenv import load_dotenv
    load_dotenv()

    token = os.getenv("TELEGRAM_BOT_TOKEN")
    if not token:
        print("❌ TELEGRAM_BOT_TOKEN is missing!")
        return

    db = Database()
    llm = GeminiClient()
    bot = PromptBot(db, llm)

    application = ApplicationBuilder().token(token).build()

    # Handlers
    application.add_handler(CommandHandler("start", bot.start))
    application.add_handler(CommandHandler("help", bot.help_command))
    application.add_handler(CommandHandler("templates", bot.templates))
    application.add_handler(CommandHandler("generate", bot.start))

    # All text messages generate prompts directly
    application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, bot.handle_message))

    print("🤖 Bot polling started successfully...")
    application.run_polling()

if __name__ == "__main__":
    main()
