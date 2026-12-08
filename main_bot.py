import os
import logging
import asyncio
from typing import Dict, List, Optional
from telegram import Update, ForceReply, InlineKeyboardMarkup, InlineKeyboardButton
from telegram.ext import (
    ApplicationBuilder, CommandHandler, MessageHandler, CallbackQueryHandler,
    ContextTypes, ConversationHandler, filters
)
from database import Database
from gemini_client import GeminiClient

# Setup logging
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)
logger = logging.getLogger(__name__)

# Conversation states
WAITING_FOR_QUERY, COLLECTING_CONTEXT, SHOWING_RESULT = range(3)

class PromptBot:
    def __init__(self, db: Database, llm: GeminiClient):
        self.db = db
        self.llm = llm
        self.user_context: Dict[int, dict] = {}

    async def start(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
        """Handle /start command"""
        user_id = update.effective_user.id
        self.db.setup_user(user_id, update.effective_user.username)

        welcome_text = (
            "👋 *Welcome to AI Prompt Generator!*\n\n"
            "I'm trained on 500+ expert prompt templates from McKinsey, Google, OpenAI, and more.\n\n"
            "To get a premium prompt, just tell me what you need!\n\n"
            "💡 *Example:* \"Generate a prompt for creating a PPT about AI trends for executives\"\n\n"
            "🚀 *Commands:*\n"
            "/generate - Start a new prompt\n"
            "/templates - See available template types\n"
            "/help - Get help"
        )

        await update.message.reply_text(
            welcome_text,
            parse_mode='Markdown'
        )
        return ConversationHandler.END

    async def help_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
        """Handle /help command"""
        await update.message.reply_text("""
Prompt Bot Help - I'm trained on 500 expert prompt templates!

🚀 How it works:
1. You describe what you need (e.g., "prompt for PPT on AI trends")
2. I ask 2-3 clarification questions
3. I generate a premium prompt following the expert R-C-T-F-S-C-Q pattern

💡 Examples:
- "Make a presentation about climate change"
- "Write a blog post about Python for beginners"
- "Create a marketing plan for a startup"
- "Design a system architecture for e-commerce"

📚 The pattern I learned:
[R]ole: Who the AI is
[C]ontext: Who, what, stakes
[T]ask: Clear verb + deliverable
[F]ramework: Named methodology
[S]tyle: Format, tone, length
[C]onstraints: What to avoid
[Q]uality bar: Self-check criteria

Type /generate to get started!
""")

    async def templates(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
        """Show available template types"""
        keyboard = [
            [InlineKeyboardButton("📊 Content & Copywriting", callback_data='content_copywriting')],
            [InlineKeyboardButton("📈 Marketing & Growth", callback_data='marketing')],
            [InlineKeyboardButton("💻 Product & Engineering", callback_data='product_management')],
            [InlineKeyboardButton("🤖 AI/ML Engineering", callback_data='ai_ml_engineering')],
            [InlineKeyboardButton("👥 Customer Support", callback_data='customer_support')],
        ]
        reply_markup = InlineKeyboardMarkup(keyboard)
        await update.message.reply_text("Choose a template category:", reply_markup=reply_markup)
        return ConversationHandler.END

    async def handle_message(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
        """Handle user's initial query"""
        user_id = update.effective_user.id
        query = update.message.text.strip()

        domain = self.db.detect_domain(query)

        self.user_context[user_id] = {
            "query": query,
            "domain": domain,
            "context_vars": {}
        }

        questions = self.db.get_context_questions(domain)
        self.user_context[user_id]["questions"] = questions

        if len(questions) > 2:
            keyboard = [
                [InlineKeyboardButton("Yes, just generate!", callback_data='quick')],
                [InlineKeyboardButton("Let me answer a few questions first", callback_data='questions')]
            ]
            reply_markup = InlineKeyboardMarkup(keyboard)
            await update.message.reply_text(
                f"Got it! I can generate a premium prompt for '{query}'.\n\n"
                f"To make it perfect, I need a bit more context:",
                reply_markup=reply_markup
            )
            return WAITING_FOR_QUERY
        else:
            await self._collect_context_and_generate(update, context)
            return ConversationHandler.END

    async def button_callback(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
        """Handle button presses"""
        query = update.callback_query
        await query.answer()

        user_id = update.effective_user.id

        if query.data == 'questions':
            await self._ask_next_question(query, user_id)
        elif query.data == 'quick':
            await self._collect_context_and_generate(update, context)

        return WAITING_FOR_QUERY

    async def _ask_next_question(self, update, user_id: int):
        """Ask user a context question"""
        if user_id not in self.user_context:
            return

        questions = self.user_context[user_id].get("questions", [])
        if not questions:
            await self._collect_context_and_generate(update, None)
            return

        question = questions.pop(0)
        self.user_context[user_id]["current_question"] = question

        keyboard = [
            [InlineKeyboardButton("Skip", callback_data='skip')],
            [InlineKeyboardButton("Use default", callback_data='default')]
        ]
        reply_markup = InlineKeyboardMarkup(keyboard)

        await update.message.reply_text(
            f"{len(self.user_context[user_id]['questions']) - len(questions) + 1}. {question}",
            reply_markup=reply_markup
        )

    async def _collect_context_and_generate(self, update, context):
        """Generate the final prompt"""
        user_id = update.effective_user.id if update else None

        if user_id not in self.user_context:
            await (update.message if update else context.bot.send_message).reply_text(
                "Let's start fresh! Tell me what prompt you need."
            )
            return

        user_data = self.user_context[user_id]
        domain = user_data["domain"]
        templates = self.db.get_prompt_templates(domain)
        best_template = templates[0]

        # FIX: Added 'topic' matching user query so templates formatting never fails
        query_text = user_data["query"]
        context_vars = {
            "task": query_text,
            "topic": query_text,
            "audience": "professionals",
            "length": "comprehensive",
            "intent": "clear and actionable",
            "goal": "success",
            "domain": domain,
            "format": "structured text",
            "tone": "professional",
            "wordcount": "flexible",
            "keywords": "N/A",
            "hook": "Attention-grabbing opening",
            "date": "2024"
        }

        if "answers" in user_data:
            context_vars.update(user_data["answers"])

        try:
            prompt = await self.llm.generate_prompt(best_template["prompt_structure"], context_vars)

            self.db.store_user_feedback(
                user_id, prompt, "generated", str(context_vars)
            )

            await self._show_result(update, prompt, best_template["name"], domain)

        except Exception as e:
            logger.error(f"Generation error: {e}")
            await (update.message if update else context.bot.send_message).reply_text(
                "Oops! Something went wrong generating your prompt. Let me try again..."
            )
            self.llm.rotate_key()

    async def _show_result(self, update, prompt: str, template_name: str, domain: str):
        """Show the generated prompt"""
        await update.message.reply_text(
            f"✨ *Premium Prompt Generated!*\n\n"
            f"Template: {template_name}\n\n"
            f"```\n{prompt}\n```\n\n"
            f"Use this prompt with any LLM!",
            parse_mode='Markdown'
        )

def main():
    """Run the bot"""
    from dotenv import load_dotenv
    load_dotenv()

    db = Database()
    llm = GeminiClient()
    bot = PromptBot(db, llm)

    application = ApplicationBuilder().token(os.getenv("TELEGRAM_BOT_TOKEN")).build()

    application.add_handler(CommandHandler("start", bot.start))
    application.add_handler(CommandHandler("help", bot.help_command))
    application.add_handler(CommandHandler("templates", bot.templates))
    application.add_handler(CommandHandler("generate", bot.start))

    application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, bot.handle_message))
    application.add_handler(CallbackQueryHandler(bot.button_callback))

    application.run_polling()

if __name__ == "__main__":
    main()
