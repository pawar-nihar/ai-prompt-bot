import os
import google.generativeai as genai
import asyncio

class GeminiClient:
    def __init__(self):
        for p in ['http_proxy', 'https_proxy', 'HTTP_PROXY', 'HTTPS_PROXY']:
            if p in os.environ: del os.environ[p]

        api_key = os.getenv("GEMINI_API_KEYS", "").strip()
        if not api_key: raise ValueError("No GEMINI_API_KEYS found")
        
        genai.configure(api_key=api_key)
        self.model = self._get_working_model()

    def _get_working_model(self):
        """Ask Google for available models and pick the first working text generator"""
        try:
            print("🔍 Auto-discovering available Gemini models...")
            for m in genai.list_models():
                if 'generateContent' in m.supported_generation_methods:
                    print(f"✅ Auto-selected available model: {m.name}")
                    return genai.GenerativeModel(m.name)
        except Exception as e:
            print(f"⚠️ Model list failed: {e}")
            
        # Fallback if list_models fails
        return genai.GenerativeModel('gemini-1.0-pro')

    async def generate_prompt(self, template: str, context_vars: dict) -> str:
        prompt = template.format(**context_vars)
        system_prompt = f"Act as an expert prompt engineer. Follow R-C-T-F-S-C-Q pattern for: {context_vars}. Template: {prompt}"
        
        try:
            response = await asyncio.to_thread(self.model.generate_content, system_prompt)
            return response.text
        except Exception as e:
            print(f"🔥 GENERATION ERROR: {str(e)}")
            raise e
