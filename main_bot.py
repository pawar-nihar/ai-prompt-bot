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
        await self.db.setup_user(user_id, update.effective_user.username)

        await update.message.reply_html(
            rf"👋 Welcome to AI Prompt Generator! \n\n"
            rf"I'm trained on 500+ expert prompt templates from McKinsey, Google, OpenAI, and more.\n\n"
            rf"To get a premium prompt, just tell me what you need!\n\n"
            rf"Example: \"Generate a prompt for creating a PPT about AI trends for executives\"\n\n"
            rf"Or use commands:\n"
            rf"/generate - Start a new prompt\n"
            rf"/templates - See available template types\n"
            rf"/help - Get help",
            reply_markup=ForceReply(selective=True)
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
            [InlineKeyboardButton("📝 Blog/Presentation", callback_data='content_copywriting')],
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

        # Detect domain
        domain = self.db.detect_domain(query)

        # Store query
        self.user_context[user_id] = {
            "query": query,
            "domain": domain,
            "context_vars": {}
        }

        # Ask context questions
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
            # Auto-generate with quick context
            await self._collect_context_and_generate(update, context)
            return ConversationHandler.END

    async def button_callback(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
        """Handle button presses"""
        query = update.callback_query
        await query.answer()

        user_id = update.effective_user.id

        if query.data == 'questions':
            # Start asking questions
            await self._ask_next_question(query, user_id)
        elif query.data == 'quick':
            # Quick generation
            await self._collect_context_and_generate(update, context)
        elif query.data.startswith('template_'):
            # Template selection
            template_type = query.data.replace('template_', '')
            await query.message.reply_text(f"Great! I'll use the {template_type} template.")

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

        # Get the best template for this use case
        # For simplicity, pick the first relevant one (in production, use embedding search)
        best_template = templates[0]

        # Build context variables
        context_vars = {
            "task": user_data["query"],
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

        # Merge any collected context
        if "answers" in user_data:
            context_vars.update(user_data["answers"])

        # Generate prompt using Gemini
        try:
            prompt = await self.llm.generate_prompt(best_template["prompt_structure"], context_vars)

            # Store feedback data
            await self.db.store_user_feedback(
                user_id, prompt, "generated", str(context_vars)
            )

            # Show result with template name
            await self._show_result(update, prompt, best_template["name"], domain)

        except Exception as e:
            logger.error(f"Generation error: {e}")
            await (update.message if update else context.bot.send_message).reply_text(
                "Oops! Something went wrong. Let me try again..."
            )
            # Rotate API key and retry
            self.llm.rotate_key()

    async def _show_result(self, update, prompt: str, template_name: str, domain: str):
        """Show the generated prompt with options"""
        reply_markup = InlineKeyboardMarkup([
            [
                InlineKeyboardButton("👍 Great!", callback_data='like'),
                InlineKeyboardButton("👎 Not quite", callback_data='dislike'),
                InlineKeyboardButton("✏️ Improve", callback_data='improve')
            ],
            [
                InlineKeyboardButton("🔄 Another template", callback_data='another'),
                InlineKeyboardButton("📚 See pattern", callback_data='pattern')
            ]
        ])

        await update.message.reply_text(
            f"✨ Premium Prompt Generated!\n\n"
            f"Template: *{template_name}* (Domain: {domain.replace('_', ' ').title()})\n\n"
            f"```\n{prompt}\n```\n\n"
            f"Use this prompt with ChatGPT, Claude, or any LLM. Follow the structure for best results!",
            parse_mode='Markdown',
            reply_markup=reply_markup
        )

    async def improve_prompt(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
        """Handle prompt improvement request"""
        user_id = update.effective_user.id
        user_data = self.user_context.get(user_id, {})

        if not user_data.get("last_prompt"):
            await update.message.reply_text("I don't have a previous prompt to improve. Let me generate one first!")
            return ConversationHandler.END

        await update.message.reply_text("What would you like to improve? (e.g., 'more details', 'simpler', 'add constraints')")

        return ConversationHandler.END


def main():
    """Run the bot"""
    from dotenv import load_dotenv
    load_dotenv()

    db = Database()
    llm = GeminiClient()
    bot = PromptBot(db, llm)

    application = ApplicationBuilder().token(os.getenv("TELEGRAM_BOT_TOKEN")).build()

    # Register handlers
    application.add_handler(CommandHandler("start", bot.start))
    application.add_handler(CommandHandler("help", bot.help_command))
    application.add_handler(CommandHandler("templates", bot.templates))
    application.add_handler(CommandHandler("generate", bot.start))  # Same as start

    application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, bot.handle_message))
    application.add_handler(CallbackQueryHandler(bot.button_callback))

    # Run the bot
    application.run_polling()


if __name__ == "__main__":
    main()