import os
from supabase import create_client

class Database:
    def __init__(self):
        # Clean proxy variables
        for p in ['http_proxy', 'https_proxy', 'HTTP_PROXY', 'HTTPS_PROXY']:
            if p in os.environ: del os.environ[p]
        
        self.url = os.getenv("SUPABASE_URL")
        self.key = os.getenv("SUPABASE_SERVICE_ROLE_KEY") or os.getenv("SUPABASE_ANON_KEY")
        self.client = create_client(self.url, self.key)

    def get_prompt_templates(self, domain: str):
        # Simplified for reliability
        return [{"name": "Premium Prompt", "prompt_structure": "Act as an expert in {domain}. Task: {task}. Follow R-C-T-F-S-C-Q pattern."}]

    def store_user_feedback(self, user_id: int, prompt: str, feedback: str, context: str):
        self.client.table("user_feedback").insert({"user_id": user_id, "prompt": prompt, "feedback": feedback, "context": context}).execute()

    def detect_domain(self, user_input: str) -> str:
        return "content_copywriting"

    def setup_user(self, user_id: int, username: str = None):
        self.client.table("users").upsert({"user_id": user_id, "username": username}, on_conflict="user_id").execute()
