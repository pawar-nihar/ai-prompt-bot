import os
import google.generativeai as genai
import asyncio
from itertools import cycle

class GeminiClient:
    def __init__(self):
        for proxy_key in ['http_proxy', 'https_proxy', 'HTTP_PROXY', 'HTTPS_PROXY']:
            if proxy_key in os.environ:
                del os.environ[proxy_key]

        api_key = os.getenv("GEMINI_API_KEYS", "").strip()
        if not api_key:
            raise ValueError("No GEMINI_API_KEYS found in environment")
        
        genai.configure(
            api_key=api_key,
            client_options={'api_endpoint': 'https://generativelanguage.googleapis.com'}
        )
        self.model = genai.GenerativeModel('gemini-1.5-flash')

    async def generate_prompt(self, template: str, context_vars: dict) -> str:
        """Generate a premium prompt using Gemini"""
        prompt_pattern = template.format(**context_vars)
        
        system_prompt = f"""
You are an elite prompt engineer trained on 500+ expert prompt engineering frameworks.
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
            # THIS WILL PRINT THE EXACT ERROR TO YOUR RENDER LOGS
            print(f"🔥 EXACT GEMINI ERROR: {str(e)}")
            raise e
