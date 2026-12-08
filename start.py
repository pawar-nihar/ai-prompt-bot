#!/usr/bin/env python3
"""
AI Prompt Generator Bot - Fast start for development
Run locally on port 8000 for testing
"""

import os
import asyncio
from dotenv import load_dotenv

# Load environment
load_dotenv()

def check_env():
    """Validate environment variables"""
    required = ['TELEGRAM_BOT_TOKEN', 'GEMINI_API_KEYS', 'SUPABASE_URL', 'SUPABASE_ANON_KEY']
    missing = [r for r in required if not os.getenv(r)]
    if missing:
        print(f"❌ Missing environment variables: {', '.join(missing)}")
        print("Please check your .env file")
        return False
    return True

def run_local():
    """Run for local development with FastAPI server"""
    from fastapi import FastAPI, Request
    from fastapi.responses import JSONResponse
    from fastapi.middleware.cors import CORSMiddleware
    import uvicorn
    from database import Database
    from gemini_client import GeminiClient

    app = FastAPI(title="AI Prompt Generator API", version="1.0")

    # CORS for local testing
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    db = Database()
    llm = GeminiClient()

    @app.get("/")
    async def root():
        return {"message": "AI Prompt Generator API", "status": "running"}

    @app.post("/generate")
    async def generate_prompt(request: Request):
        data = await request.json()
        query = data.get("query", "")
        user_id = data.get("user_id", 0)

        # Detect domain
        domain = db.detect_domain(query)

        # Get templates
        templates = db.get_prompt_templates(domain)
        template = templates[0]  # Pick first relevant

        # Context variables
        context_vars = {
            "task": query,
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

        # Generate prompt
        result = await llm.generate_prompt(template["prompt_structure"], context_vars)

        return {"prompt": result, "template": template["name"], "domain": domain}

    @app.post("/feedback")
    async def feedback(request: Request):
        data = await request.json()
        await db.store_user_feedback(
            user_id=data["user_id"],
            prompt=data["prompt"],
            feedback=data["feedback"],
            context=str(data.get("context", ""))
        )
        return {"status": "recorded"}

    # Run the server
    port = int(os.getenv("PORT", 8000))
    print(f"🚀 Starting API server on http://localhost:{port}")
    uvicorn.run(app, host="0.0.0.0", port=port)

def run_bot():
    """Run the Telegram bot directly"""
    if not check_env():
        return

    print("🤖 Starting Telegram Bot...")
    from main_bot import main
    main()

if __name__ == "__main__":
    import sys

    if len(sys.argv) > 1 and sys.argv[1] == "api":
        run_local()
    else:
        run_bot()