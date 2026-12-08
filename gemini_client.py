import os
import google.generativeai as genai
import asyncio
from itertools import cycle

class GeminiClient:
    def __init__(self):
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
        """Configure client and auto-pick free-tier models (avoid -pro which has 0 quota)"""
        genai.configure(api_key=key)
        
        try:
            available_models = list(genai.list_models())
            valid_models = [
                m.name for m in available_models 
                if 'generateContent' in m.supported_generation_methods
            ]
            print(f"📋 Available Gemini models: {valid_models}")
            
            # EXCLUDE "-pro" models because free tier gives them 0 quota!
            # Prioritize flash models with high free quotas:
            free_tier_preference = [
                'gemini-2.0-flash',
                'gemini-1.5-flash-8b',
                'gemini-1.5-flash',
                'gemini-flash'
            ]
            
            chosen = None
            for pref in free_tier_preference:
                for vm in valid_models:
                    if pref in vm and '-pro' not in vm:
                        chosen = vm
                        break
                if chosen:
                    break
            
            # If no flash model found, pick any non-pro model
            if not chosen:
                non_pro = [m for m in valid_models if '-pro' not in m]
                if non_pro:
                    chosen = non_pro[0]
                elif valid_models:
                    chosen = valid_models[0]
                
            if chosen:
                print(f"✅ Selected free-tier model: {chosen}")
                self.model = genai.GenerativeModel(chosen)
            else:
                print("⚠️ Fallback to gemini-1.5-flash")
                self.model = genai.GenerativeModel('gemini-1.5-flash')
                
        except Exception as e:
            print(f"⚠️ Model discovery failed: {e}")
            self.model = genai.GenerativeModel('gemini-1.5-flash')

    def rotate_key(self):
        """Rotate to next key when quota is hit"""
        key = next(self.key_cycle)
        self._configure_client(key)
        return key

    async def generate_prompt(self, template: str, context_vars: dict) -> str:
        """Generate a premium prompt using the chosen free-tier model"""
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
            print(f"⚠️ Generation failed with {e}, rotating key...")
            self.rotate_key()
            response = await asyncio.to_thread(self.model.generate_content, system_prompt)
            return response.text
