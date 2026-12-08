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
        """Switch to a different API key"""
        genai.configure(api_key=key)
        # Using the standard, robust model name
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

Your task: Generate a high-quality prompt following the R-C-T-F-S-C-Q pattern:
- Role: Who is the AI?
- Context: Who, what, stakes?
- Task: Clear verb + deliverable
- Framework: Named methodology
- Style: Format, tone, length
- Quality Bar: Self-check criteria

User's context: {context_vars}

Template pattern: {prompt}

Generate the complete prompt. Be specific, detailed, and professional. Follow the exact structure.
"""

        # Corrected configuration usage
        config = genai.types.GenerationConfig(
            temperature=0.7,
            top_p=0.95,
            max_output_tokens=1500
        )

        try:
            response = await asyncio.to_thread(
                self.model.generate_content,
                system_prompt,
                generation_config=config
            )
            return response.text
        except Exception as e:
            if "quota" in str(e).lower() or "429" in str(e) or "404" in str(e):
                self.rotate_key()
                # Retry once
                response = await asyncio.to_thread(
                    self.model.generate_content,
                    system_prompt,
                    generation_config=config
                )
                return response.text
            else:
                raise e

    async def improve_prompt(self, current_prompt: str, feedback: str) -> str:
        """Refine an existing prompt based on user feedback"""
        system_prompt = f"""
Improve this prompt based on feedback: "{feedback}"

Current prompt:
{current_prompt}

Make specific improvements. Maintain the 6-slot structure (Role, Context, Task, Framework, Style, Quality Bar).
"""

        response = await asyncio.to_thread(
            self.model.generate_content,
            system_prompt
        )
        return response.text
