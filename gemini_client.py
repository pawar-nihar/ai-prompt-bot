import os
from google import genai
from google.genai import types

class GeminiClient:
    def __init__(self):
        for p in ['http_proxy', 'https_proxy', 'HTTP_PROXY', 'HTTPS_PROXY']:
            if p in os.environ: del os.environ[p]

        api_key = os.getenv("GEMINI_API_KEYS", "").strip()
        # Use the modern GenAI Client (v3)
        self.client = genai.Client(api_key=api_key)
        self.model_name = "gemini-1.5-flash"

    def generate_prompt(self, template: str, context_vars: dict) -> str:
        prompt = template.format(**context_vars)
        system_prompt = f"Act as an expert prompt engineer. Task: {prompt}. Follow R-C-T-F-S-C-Q pattern."
        
        response = self.client.models.generate_content(
            model=self.model_name,
            contents=system_prompt
        )
        return response.text
