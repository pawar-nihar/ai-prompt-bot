import os
from supabase import create_client, Client
from typing import List, Dict, Optional
import json

class Database:
    def __init__(self):
        self.url = os.getenv("SUPABASE_URL")
        # Try Service Role Key first, then Anon Key as fallback
        self.key = os.getenv("SUPABASE_SERVICE_ROLE_KEY") or os.getenv("SUPABASE_ANON_KEY")
        
        if not self.url or not self.key:
            print(f"❌ DATABASE ERROR: Missing Supabase credentials!")
            print(f"URL: {'Set' if self.url else 'MISSING'}")
            print(f"Key: {'Set' if self.key else 'MISSING'}")
            raise ValueError("Supabase URL and Key are required")
            
        try:
            self.client: Client = create_client(self.url, self.key)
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
        # If domain not found, return a generic prompt engineering template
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
        except:
            print("⚠️ Could not save feedback (Table might not exist yet)")

    def detect_domain(self, user_input: str) -> str:
        keywords = user_input.lower()
        if any(w in keywords for w in ["ppt", "slide", "presentation", "blog"]):
            return "content_copywriting"
        return "ai_ml_engineering"

    def setup_user(self, user_id: int, username: str = None):
        try:
            data = {"user_id": user_id, "username": username}
            self.client.table("users").upsert(data).execute()
        except:
            print("⚠️ Could not setup user (Table might not exist yet)")
        return True

    def get_context_questions(self, domain: str) -> List[str]:
        return ["Who is the audience?", "What is the primary goal?"]
