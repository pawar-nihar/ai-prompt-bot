import os
import asyncio
from google import genai
from google.genai import types
from itertools import cycle

class GeminiClient:
    def __init__(self):
        for p in ['http_proxy', 'https_proxy', 'HTTP_PROXY', 'HTTPS_PROXY']:
            if p in os.environ: del os.environ[p]

        api_keys = os.getenv("GEMINI_API_KEYS", "").split(",")
        self.keys = [k.strip() for k in api_keys if k.strip()]
        if not self.keys: raise ValueError("No GEMINI_API_KEYS found")
        
        self.key_cycle = cycle(self.keys)
        self.client = genai.Client(api_key=self.keys[0])
        self.model_name = "gemini-1.5-flash" # Default to stable Flash

    def rotate_key(self):
        key = next(self.key_cycle)
        self.client = genai.Client(api_key=key)
        return key

    async def generate_prompt(self, template: str, context_vars: dict) -> str:
        prompt = template.format(**context_vars)
        system_prompt = f"Act as an expert prompt engineer. Follow R-C-T-F-S-C-Q pattern for: {context_vars}. Template: {prompt}"
        
        try:
            # New GenAI SDK call
            response = await asyncio.to_thread(
                self.client.models.generate_content,
                model=self.model_name,
                contents=system_prompt
            )
            return response.text
        except Exception as e:
            print(f"🔥 GENAI ERROR: {str(e)}")
            self.rotate_key()
            response = await asyncio.to_thread(
                self.client.models.generate_content,
                model=self.model_name,
                contents=system_prompt
            )
            return response.text
