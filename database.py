import os
from supabase import create_client, Client
from typing import List, Dict, Optional
import json

class Database:
    def __init__(self):
        self.url = os.getenv("SUPABASE_URL")
        # Use Service Role Key specifically
        self.key = os.getenv("SUPABASE_SERVICE_ROLE_KEY")
        
        # DEBUG: Print key prefix to logs to verify what Render sees
        if self.key:
            print(f"DEBUG: Using key starting with: {self.key[:4]}...")
        else:
            print("❌ DATABASE ERROR: SUPABASE_SERVICE_ROLE_KEY is missing!")
            
        if not self.url or not self.key:
            raise ValueError("Supabase URL and Key are required")
            
        try:
            self.client: Client = create_client(self.url, self.key)
        except Exception as e:
            print(f"❌ Supabase Connection Failed: {e}")
            raise e
    
    # ... (Keep the rest of the file exactly as it was)
