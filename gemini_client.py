import os
import google.generativeai as genai
import asyncio

class GeminiClient:
    def __init__(self):
        # 1. Brutal proxy cleanup
        for p in ['http_proxy', 'https_proxy', 'HTTP_PROXY', 'HTTPS_PROXY']:
            if p in os.environ: del os.environ[p]

        api_key = os.getenv("GEMINI_API_KEYS", "").strip()
        if not api_key: raise ValueError("No GEMINI_API_KEYS")
        
        genai.configure(api_key=api_key)
        # 2. Hard-force to the free-tier model. No auto-detection, no guessing.
        self.model = genai.GenerativeModel('gemini-1.5-flash')

    async def generate_prompt(self, template: str, context_vars: dict) -> str:
        prompt = template.format(**context_vars)
        system_prompt = f"Act as an expert prompt engineer. Follow R-C-T-F-S-C-Q pattern for: {context_vars}. Template: {prompt}"
        
        try:
            # 3. Use standard generation method
            response = await asyncio.to_thread(self.model.generate_content, system_prompt)
            return response.text
        except Exception as e:
            print(f"🔥 FINAL ERROR: {str(e)}")
            raise e
