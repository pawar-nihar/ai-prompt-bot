# AI Prompt Generator Bot
Free 24/7 Telegram bot that writes premium prompts from 500+ templates

## Quick Start (Free 24/7)

1. **Get Telegram Bot Token**: Talk to @BotFather → /newbot → copy token
2. **Set Environment**:
   ```bash
   cp .env.example .env
   # Edit .env with your keys
   ```
3. **Deploy** (Pick ONE below):

### Option A: Render (Free Tier)
- Connect GitHub repo to Render.com
- Set environment vars in dashboard
- Auto-deploys from main branch

### Option B: Railway (Free Tier)  
- Link GitHub repo
- Add environment vars
- Auto-deploys

### Option C: Local (for testing)
```bash
pip install -r requirements.txt
python main.py
```

## Architecture
- **Bot**: Python python-telegram-bot
- **API**: FastAPI + Uvicorn  
- **DB**: Supabase (PostgreSQL)
- **LLM**: Google Gemini 1.5 Flash

## Environment Variables
```
TELEGRAM_BOT_TOKEN=your_bot_token
GEMINI_API_KEYS=key1,key2,key3
SUPABASE_URL=https://xxx.supabase.co
SUPABASE_KEY=your_anon_key
```

## API Endpoints
- `POST /generate-prompt` - Main prompt generation
- `POST /feedback` - Store user feedback
- `GET /templates` - List template categories

## Bot Commands
- `/start` - Welcome & setup
- `/generate [topic]` - Generate prompt
- `/improve` - Refine current prompt
- `/my-feedback` - See your history

## Prompt Structure (Learned from 500 PDFs)
Every prompt = 6 slots:
1. **Role** - Who is the AI?
2. **Context** - Who, what, stakes?
3. **Task** - Clear verb + deliverable
4. **Structure** - Frameworks to use
5. **Style** - Format, tone, length
6. **Quality Bar** - How to evaluate

## Domains Covered (25 total)
Business, Marketing, Sales, Product, Engineering, Data Science, AI/ML, Cybersecurity, Finance, Entrepreneurship, Education, Healthcare, Legal, Creative, Content, Design, Research, Productivity, Career, Leadership, Support, Supply Chain, Sustainability, Public Policy, Emerging Tech

## Usage Flow
1. User: "generate prompt for ppt on ai trends"
2. Bot: "What's the audience? [Executives/Students/Team]"
3. User: "Executives"  
4. Bot: "What's your goal? [Inspire/Persuade/Inform]"
5. User: "Inspire"
6. Bot: Generates premium prompt using the 6-slot pattern