import os
import sys
import multiprocessing
import uvicorn
from dotenv import load_dotenv

load_dotenv()

def check_env():
    required = ['TELEGRAM_BOT_TOKEN', 'GEMINI_API_KEYS', 'SUPABASE_URL']
    # Check if at least one Supabase key is present
    has_supabase_key = os.getenv("SUPABASE_SERVICE_ROLE_KEY") or os.getenv("SUPABASE_ANON_KEY")
    
    missing = [r for r in required if not os.getenv(r)]
    if not has_supabase_key:
        missing.append("SUPABASE_SERVICE_ROLE_KEY or SUPABASE_ANON_KEY")
        
    if missing:
        print(f"❌ Missing variables: {', '.join(missing)}")
        return False
    return True

def run_api():
    from fastapi import FastAPI
    app = FastAPI()
    @app.get("/")
    @app.get("/health")
    def health(): return {"status": "ok"}
    
    port = int(os.getenv("PORT", 8000))
    uvicorn.run(app, host="0.0.0.0", port=port)

def run_bot():
    from main_bot import main
    try:
        main()
    except Exception as e:
        print(f"❌ Bot Error: {e}")

if __name__ == "__main__":
    if not check_env():
        sys.exit(1)
    
    print("🚀 Starting Bot and API...")
    multiprocessing.Process(target=run_bot).start()
    run_api()
