import os
import google.generativeai as genai
import asyncio
from typing import List, Optional
from itertools import cycle
import json

class GeminiClient:
    def __init__(self):
        api_keys = os.getenv("GEMINI_API_KEYS", "").split(",")
        self.keys = [k.strip() for k in api_keys if k.strip()]
        if not self.keys:
            raise ValueError("No GEMINI_API_KEYS found in environment")
        self.key_cycle = cycle(self.keys)
        self._configure_client(self.keys[0])

    def _configure_client(self, key: str):
        """Switch to a different API key and auto-select a working model"""
        genai.configure(api_key=key)
        
        # Auto-detect a working model
        try:
            models = genai.list_models()
            for m in models:
                # Find a model that supports generation and is a Gemini 1.5 variant
                if 'generateContent' in m.supported_generation_methods and 'gemini-1.5' in m.name:
                    self.model = genai.GenerativeModel(m.name)
                    print(f"✅ Auto-selected model: {m.name}")
                    return
            
            # Fallback if specific search fails
            self.model = genai.GenerativeModel('gemini-1.5-flash')
            print("⚠️ Used default model fallback")
        except Exception as e:
            print(f"⚠️ Could not auto-detect model, using default: {e}")
            self.model = genai.GenerativeModel('gemini-1.5-flash')

    def rotate_key(self):
        """Rotate to next key when current one exceeds quota"""
        key = next(self.key_cycle)
        self._configure_client(key)
        return key

    async def generate_prompt(self, template: str, context_vars: dict) -> str:
        """Generate a premium prompt using Gemini"""
        prompt = template.format(**context_vars)
        system_prompt = f"""
You are a premium prompt engineer trained on 500+ expert templates.
Generate a high-quality prompt following the R-C-T-F-S-C-Q pattern based on: {context_vars}
Template: {prompt}
"""
        config = genai.types.GenerationConfig(temperature=0.7, top_p=0.95, max_output_tokens=1500)

        try:
            response = await asyncio.to_thread(self.model.generate_content, system_prompt, generation_config=config)
            return response.text
        except Exception as e:
            if "quota" in str(e).lower() or "429" in str(e) or "404" in str(e):
                self.rotate_key()
                response = await asyncio.to_thread(self.model.generate_content, system_prompt, generation_config=config)
                return response.text
            else:
                raise e
