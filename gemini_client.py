import os
import google.generativeai as genai
import asyncio
from itertools import cycle

class GeminiClient:
    def __init__(self):
        # 1. Clean proxy environment vars (CRITICAL for Render)
        for proxy_key in ['http_proxy', 'https_proxy', 'HTTP_PROXY', 'HTTPS_PROXY']:
            if proxy_key in os.environ:
                del os.environ[proxy_key]

        api_keys = os.getenv("GEMINI_API_KEYS", "").split(",")
        self.keys = [k.strip() for k in api_keys if k.strip()]
        if not self.keys:
            raise ValueError("No GEMINI_API_KEYS found")
        
        self.key_cycle = cycle(self.keys)
        self._configure_client(self.keys[0])

    def _configure_client(self, key: str):
        """Configure client and auto-discover a working model"""
        genai.configure(
            api_key=key,
            client_options={'api_endpoint': 'https://generativelanguage.googleapis.com'}
        )
        
        # Auto-discover a working model
        try:
            # List all available models
            models = genai.list_models()
            # Look for a 1.5 flash model
            for m in models:
                if 'gemini-1.5-flash' in m.name:
                    self.model = genai.GenerativeModel(m.name)
                    print(f"✅ Auto-selected model: {m.name}")
                    return
            
            # Fallback
            self.model = genai.GenerativeModel('gemini-1.5-flash')
        except Exception as e:
            print(f"⚠️ Auto-discovery failed, using default: {e}")
            self.model = genai.GenerativeModel('gemini-1.5-flash')

    def rotate_key(self):
        key = next(self.key_cycle)
        self._configure_client(key)
        return key

    async def generate_prompt(self, template: str, context_vars: dict) -> str:
        prompt = template.format(**context_vars)
        system_prompt = f"Act as a premium prompt engineer. Generate a high-quality prompt following the R-C-T-F-S-C-Q pattern based on: {context_vars}. Template: {prompt}"

        try:
            return await asyncio.to_thread(self.model.generate_content, system_prompt)
        except Exception as e:
            # If it fails, rotate key AND retry once
            self.rotate_key()
            return await asyncio.to_thread(self.model.generate_content, system_prompt)
