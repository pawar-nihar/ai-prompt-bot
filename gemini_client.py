import os
import google.generativeai as genai
import asyncio

class GeminiClient:
    def __init__(self):
        for proxy_key in ['http_proxy', 'https_proxy', 'HTTP_PROXY', 'HTTPS_PROXY']:
            if proxy_key in os.environ:
                del os.environ[proxy_key]

        api_key = os.getenv("GEMINI_API_KEYS", "").strip()
        if not api_key:
            raise ValueError("No GEMINI_API_KEYS found in environment")
        
        genai.configure(api_key=api_key)
        self.model = genai.GenerativeModel('gemini-1.5-flash')

    async def generate_prompt(self, template: str, context_vars: dict) -> str:
        prompt_pattern = template.format(**context_vars)
        system_prompt = f"""
You are an expert prompt engineer. 
Task: Generate a high-quality prompt following the R-C-T-F-S-C-Q pattern (Role, Context, Task, Framework, Style, Constraints, Quality bar).

User request: {context_vars.get('task', '')}
Template structure to follow: {prompt_pattern}
"""

        try:
            response = await asyncio.to_thread(self.model.generate_content, system_prompt)
            
            # Check if response was blocked by safety filters
            if not response.candidates or not response.candidates[0].content.parts:
                return "Error: Gemini blocked this request due to safety settings. Try a different phrasing."
                
            return response.text
        except Exception as e:
            print(f"🔥 GEMINI EXCEPTION: {str(e)}")
            raise e
