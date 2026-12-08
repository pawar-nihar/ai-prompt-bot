import os
import google.generativeai as genai
import asyncio
from itertools import cycle

class GeminiClient:
    def __init__(self):
        # Clean proxy env vars that break Supabase/Gemini on Render
        for proxy_key in ['http_proxy', 'https_proxy', 'HTTP_PROXY', 'HTTPS_PROXY']:
            if proxy_key in os.environ:
                del os.environ[proxy_key]

        api_keys = os.getenv("GEMINI_API_KEYS", "").split(",")
        self.keys = [k.strip() for k in api_keys if k.strip()]
        if not self.keys:
            raise ValueError("No GEMINI_API_KEYS found in environment")
        
        self.key_cycle = cycle(self.keys)
        self._configure_client(self.keys[0])

    def _configure_client(self, key: str):
        """Configure client with stable endpoint and model"""
        genai.configure(
            api_key=key,
            client_options={'api_endpoint': 'https://generativelanguage.googleapis.com'}
        )
        self.model = genai.GenerativeModel('gemini-1.5-flash')

    def rotate_key(self):
        """Rotate to next key when quota is hit"""
        key = next(self.key_cycle)
        self._configure_client(key)
        return key

    async def generate_prompt(self, template: str, context_vars: dict) -> str:
        """Generate a premium prompt using Gemini"""
        prompt_pattern = template.format(**context_vars)
        
        system_prompt = f"""
You are a elite prompt engineer trained on 500+ expert prompt engineering frameworks (McKinsey, Google, OpenAI).
Your task is to take the user's request and turn it into an exceptionally detailed, professional prompt following the R-C-T-F-S-C-Q pattern (Role, Context, Task, Framework, Style, Constraints, Quality bar).

User context variables: {context_vars}
Base Template Structure: {prompt_pattern}

Generate the final, fully fleshed-out prompt now. Output only the prompt in clean markdown.
"""

        try:
            response = await asyncio.wait_for(
                asyncio.to_thread(self.model.generate_content, system_prompt),
                timeout=30.0
            )
            return response.text
        except Exception as e:
            if "quota" in str(e).lower() or "429" in str(e) or "404" in str(e):
                print(f"⚠️ Rotating API key due to error: {e}")
                self.rotate_key()
                response = await asyncio.to_thread(self.model.generate_content, system_prompt)
                return response.text
            else:
                raise e
