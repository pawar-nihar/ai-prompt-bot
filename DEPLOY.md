# Deployment Guide

## Quick Deploy Options (Free Tier)

### Option 1: Render (Easiest)
1. Push to GitHub
2. Go to render.com → New Web Service
3. Connect your repo
4. Set environment variables (see README.md)
5. Set `START_COMMAND` to: `pip install -r requirements.txt && python start.py api`
6. Done! Bot runs 24/7

### Option 2: Railway
1. Push to GitHub
2. Go to railway.app → New Project → Deploy from GitHub
3. Add environment variables
4. Bot auto-deploys

### Option 3: Fly.io (Free $6 credit/month)
```bash
flyctl launch
flyctl secrets set TELEGRAM_BOT_TOKEN=your_token
flyctl secrets set GEMINI_API_KEYS=your_keys
flyctl secrets set SUPABASE_URL=your_url
flyctl secrets set SUPABASE_KEY=your_key
flyctl deploy
```

### Option 4: Local with PM2 (Always On)
```bash
pip install -r requirements.txt
pip install pm2
pm2 start "python start.py api" --name prompt-bot
pm2 startup
pm2 save
```
Now keep your PC on 24/7 or use a budget VPS (~$5/month).

## Environment Variables

| Variable | Value | Notes |
|----------|-------|-------|
| TELEGRAM_BOT_TOKEN | From @BotFather | Create new bot → /newbot |
| GEMINI_API_KEYS | Comma-separated keys | Get free keys from aistudio.google.com |
| SUPABASE_URL | From Supabase dashboard | `https://xxx.supabase.co` |
| SUPABASE_ANON_KEY | From Supabase dashboard | Project Settings → API |
| SUPABASE_SERVICE_ROLE_KEY | From Supabase dashboard | Project Settings → API |
| ADMIN_CHAT_ID | Your Telegram ID | Optional: for bot notifications |

## Get Your Telegram Bot Token
1. Open Telegram → Search @BotFather
2. Send `/newbot`
3. Follow prompts → Copy the token

## Get Gemini API Keys
1. Go to aistudio.google.com
2. Create project → Enable Gemini API
3. Get API key (you can have multiple)

## Set Up Supabase (Free Tier)
1. Go to supabase.com → New Project
2. Create with default settings (free 500MB)
3. Copy Project URL and Anon Key
4. Go to SQL Editor → Run supabase_schema.sql

## Bot Commands After Deployment

`/start` - Start conversation
`/generate` - Generate a premium prompt
`/help` - View help
`/templates` - Browse template types

## Scaling Tips

1. **Add more Gemini keys** - Auto-rotation prevents quota limits
2. **Supabase RLS** - Add row-level security for multi-user features
3. **Caching** - Add Redis for frequently requested prompts
4. **Load balancer** - Use multiple instances for high traffic

## Monitoring
- Check logs: Render/Railway dashboard
- Health: Visit https://your-app-url.com/
- Bot status: Send /status to the bot

## Troubleshooting

**Bot not responding:**
- Check TELEGRAM_BOT_TOKEN in environment
- Check Supabase connection
- Check Gemini API key validity

**Quota errors:**
- Add more Gemini API keys to GEMINI_API_KEYS
- Bot auto-rotates to next key

**Database errors:**
- Run supabase_schema.sql in Supabase SQL editor
- Check all environment variables