import os
import sys
import time
import logging
import multiprocessing
import uvicorn
from dotenv import load_dotenv

load_dotenv()

logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO,
)


def check_env():
    required = ["TELEGRAM_BOT_TOKEN", "GEMINI_API_KEYS", "SUPABASE_URL"]
    has_supabase_key = os.getenv("SUPABASE_SERVICE_ROLE_KEY") or os.getenv("SUPABASE_ANON_KEY")

    missing = [r for r in required if not os.getenv(r)]
    if not has_supabase_key:
        missing.append("SUPABASE_SERVICE_ROLE_KEY or SUPABASE_ANON_KEY")

    if missing:
        print(f"❌ Missing variables: {', '.join(missing)}")
        return False
    return True


def run_bot():
    import traceback
    try:
        from main_bot import main
        main()
    except Exception:
        print("❌ Bot crashed:\n" + traceback.format_exc(), flush=True)
        sys.exit(1)  # non-zero exit so the parent knows


def run_api():
    from fastapi import FastAPI

    app = FastAPI()

    # GET and HEAD: uptime monitors often use HEAD
    @app.api_route("/", methods=["GET", "HEAD"])
    @app.api_route("/health", methods=["GET", "HEAD"])
    def health():
        return {"status": "ok"}

    port = int(os.getenv("PORT", 8000))
    uvicorn.run(app, host="0.0.0.0", port=port)


def bot_supervisor():
    """Restart the bot process if it dies, with a pause to avoid a crash loop."""
    while True:
        p = multiprocessing.Process(target=run_bot, daemon=True)  # daemon: dies with the web server
        p.start()
        p.join()
        print(f"⚠️ Bot process exited (code {p.exitcode}). Restarting in 10s...", flush=True)
        time.sleep(10)


if __name__ == "__main__":
    if not check_env():
        sys.exit(1)

    print("🚀 Starting Bot and API...", flush=True)
    import threading
    threading.Thread(target=bot_supervisor, daemon=True).start()
    run_api()
