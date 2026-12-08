#!/usr/bin/env python3
"""
AI Prompt Generator Bot - High Performance Multi-Process Starter
Runs both FastAPI and Telegram Bot 24/7
"""

import os
import sys
import multiprocessing
import uvicorn
from dotenv import load_dotenv

# Load environment
load_dotenv()

def check_env():
    """Validate environment variables"""
    required = ['TELEGRAM_BOT_TOKEN', 'GEMINI_API_KEYS', 'SUPABASE_URL', 'SUPABASE_ANON_KEY']
    missing = [r for r in required if not os.getenv(r)]
    if missing:
        print(f"❌ Missing environment variables: {', '.join(missing)}")
        return False
    return True

def run_api():
    """Run FastAPI server for health checks and API access"""
    from fastapi import FastAPI, Request
    from fastapi.middleware.cors import CORSMiddleware
    from database import Database
    from gemini_client import GeminiClient

    app = FastAPI(title="AI Prompt Bot API")
    app.add_middleware(CORSMiddleware, allow_origins=["*"])

    db = Database()
    llm = GeminiClient()

    @app.get("/")
    @app.get("/health")
    async def health():
        return {"status": "ok", "service": "prompt-bot"}

    @app.post("/generate")
    async def generate(request: Request):
        data = await request.json()
        query = data.get("query", "")
        domain = db.detect_domain(query)
        templates = db.get_prompt_templates(domain)
        result = await llm.generate_prompt(templates[0]["prompt_structure"], {"task": query})
        return {"prompt": result}

    port = int(os.getenv("PORT", 8000))
    print(f"🚀 API Health Check on port {port}")
    uvicorn.run(app, host="0.0.0.0", port=port)

def run_bot():
    """Run Telegram Bot"""
    print("🤖 Starting Telegram Bot...")
    from main_bot import main
    try:
        main()
    except Exception as e:
        print(f"❌ Bot crashed: {e}")

if __name__ == "__main__":
    if not check_env():
        sys.exit(1)

    # Use multiprocessing to run BOTH at once
    # Render expects a web server on $PORT, so API runs in main process
    # Bot runs in a separate process
    bot_process = multiprocessing.Process(target=run_bot)
    bot_process.start()

    # Run API in main process to keep Render happy
    run_api()
