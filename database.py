import os
from supabase import create_client, Client
from typing import List, Dict, Optional

class Database:
    def __init__(self):
        # FIX: Remove proxy env vars that cause Supabase to crash on Render
        for key in ['http_proxy', 'https_proxy', 'HTTP_PROXY', 'HTTPS_PROXY']:
            if key in os.environ:
                del os.environ[key]

        self.url = os.getenv("SUPABASE_URL")
        self.key = os.getenv("SUPABASE_SERVICE_ROLE_KEY") or os.getenv("SUPABASE_ANON_KEY")
        
        if not self.url or not self.key:
            raise ValueError("Supabase URL and Key are required")
            
        try:
            # Create client without any extra arguments
            self.client: Client = create_client(self.url, self.key)
            print("✅ Supabase Connected Successfully!")
        except Exception as e:
            print(f"❌ Supabase Connection Failed: {e}")
            raise e

    def get_prompt_templates(self, domain: str) -> List[Dict]:
        templates = {
            "content_copywriting": [
                {
                    "name": "ChatGPT PPT Generation",
                    "prompt_structure": "Act as [Role: Presentation Designer]. \nContext: You are creating a presentation for {audience} about {topic}. The goal is to {goal}. \nTask: Generate complete PPT slide breakdown. \nOutput: JSON structure with slides. \nBar: No more than 6 bullets per slide."
                }
            ]
        }
        return templates.get(domain, [
            {
                "name": "Generic Assistant",
                "prompt_structure": "Act as an expert in {domain}. Task: {task}. Use R-C-T-F-S-C-Q pattern."
            }
        ])

    def store_user_feedback(self, user_id: int, prompt: str, feedback: str, context: str):
        try:
            data = {"user_id": user_id, "prompt": prompt, "feedback": feedback, "context": context}
            self.client.table("user_feedback").insert(data).execute()
        except Exception as e:
            print(f"⚠️ Could not save feedback: {e}")

    def detect_domain(self, user_input: str) -> str:
        keywords = user_input.lower()
        if any(w in keywords for w in ["ppt", "slide", "presentation", "blog"]):
            return "content_copywriting"
        return "ai_ml_engineering"

    def setup_user(self, user_id: int, username: str = None):
        try:
            data = {"user_id": user_id, "username": username}
            self.client.table("users").upsert(data).execute()
        except Exception as e:
            print(f"⚠️ Could not setup user: {e}")
        return True

    def get_context_questions(self, domain: str) -> List[str]:
        return ["Who is the audience?", "What is the primary goal?"]
