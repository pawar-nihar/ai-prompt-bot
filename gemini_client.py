import os
import google.generativeai as genai
import asyncio
from itertools import cycle

class GeminiClient:
    def __init__(self):
        # Clean proxy env vars that break Render
        for proxy_key in ['http_proxy', 'https_proxy', 'HTTP_PROXY', 'HTTPS_PROXY']:
            if proxy_key in os.environ:
                del os.environ[proxy_key]

        api_keys = os.getenv("GEMINI_API_KEYS", "").split(",")
        self.keys = [k.strip() for k in api_keys if k.strip()]
        if not self.keys:
            raise ValueError("No GEMINI_API_KEYS found in environment")
        
        self.key_cycle = cycle(self.keys)
        self.model = None
        self._configure_client(self.keys[0])

    def _configure_client(self, key: str):
        """Configure client and auto-pick ANY model Google offers"""
        genai.configure(api_key=key)
        
        # Query Google for supported models
        try:
            available_models = list(genai.list_models())
            valid_models = [
                m.name for m in available_models 
                if 'generateContent' in m.supported_generation_methods
            ]
            print(f"📋 Available Gemini models for this key: {valid_models}")
            
            # Prefer 1.5-flash, then 1.5-pro, then 1.0-pro, then ANY valid model
            chosen = None
            for preferred in ['gemini-1.5-flash', 'gemini-1.5-pro', 'gemini-1.0-pro', 'gemini-pro']:
                for vm in valid_models:
                    if preferred in vm:
                        chosen = vm
                        break
                if chosen:
                    break
            
            if not chosen and valid_models:
                chosen = valid_models[0]
                
            if chosen:
                print(f"✅ Selected model: {chosen}")
                self.model = genai.GenerativeModel(chosen)
            else:
                print("⚠️ No generateContent models found in list, falling back to gemini-pro")
                self.model = genai.GenerativeModel('gemini-pro')
                
        except Exception as e:
            print(f"⚠️ Model discovery failed: {e}, falling back to gemini-pro")
            self.model = genai.GenerativeModel('gemini-pro')

    def rotate_key(self):
        """Rotate to next key when quota is hit"""
        key = next(self.key_cycle)
        self._configure_client(key)
        return key

    async def generate_prompt(self, template: str, context_vars: dict) -> str:
        """Generate a premium prompt using whichever model was selected"""
        prompt_pattern = template.format(**context_vars)
        
        system_prompt = f"""
You are an elite prompt engineer trained on 500+ expert prompt engineering frameworks (McKinsey, Google, OpenAI).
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
            print(f"⚠️ Model generation failed ({e}), rotating key...")
            self.rotate_key()
            response = await asyncio.to_thread(self.model.generate_content, system_prompt)
            return response.text
