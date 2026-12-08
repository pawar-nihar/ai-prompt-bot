import os
import google.generativeai as genai
import asyncio
from typing import List, Optional
from itertools import cycle

class GeminiClient:
    def __init__(self):
        api_keys = os.getenv("GEMINI_API_KEYS", "").split(",")
        self.keys = [k.strip() for k in api_keys if k.strip()]
        if not self.keys:
            raise ValueError("No GEMINI_API_KEYS found in environment")
        self.current_key_index = 0
        self.key_cycle = cycle(self.keys)
        self._configure_client(self.keys[0])

        def _configure_client(self, key: str):
        """Switch to a different API key"""
        genai.configure(api_key=key)
        # Using a more robust model name
        self.model = genai.GenerativeModel('gemini-1.5-flash-latest')

    def rotate_key(self):
        """Rotate to next key when current one exceeds quota"""
        next(self.key_cycle)
        key = next(self.key_cycle)
        self._configure_client(key)
        return key

    async def generate_prompt(self, template: str, context_vars: dict) -> str:
        """Generate a premium prompt using Gemini"""
        # Fill template with context
        prompt = template.format(**context_vars)

        # Build the instruction for Gemini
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

        try:
            response = await asyncio.to_thread(
                self.model.generate_content,
                system_prompt,
                generation_config=genai.GenerationConfig(
                    temperature=0.7,  # Slightly creative but structured
                    top_p=0.95,
                    max_output_tokens=1500
                )
            )
            return response.text
        except Exception as e:
            if "quota" in str(e).lower() or "429" in str(e):
                # Rotate key and retry once
                self.rotate_key()
                try:
                    response = await asyncio.to_thread(
                        self.model.generate_content,
                        system_prompt,
                        generation_config=genai.GenerationConfig(
                            temperature=0.7,
                            top_p=0.95,
                            max_output_tokens=1500
                        )
                    )
                    return response.text
                except Exception:
                    raise e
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
            system_prompt,
            generation_config=genai.GenerationConfig(temperature=0.5)
        )
        return response.text

    async def auto_generate_context(self, query: str) -> dict:
        """Infer missing context variables from user's initial query"""
        system_prompt = f"""
Analyze this query and extract what's needed for the 6-slot prompt structure:

Query: "{query}"

Extract:
1. Role: What expert should the AI be?
2. Context: Who/What/Stakes?
3. Task: Clear action + deliverable
4. Framework: Any named methodology
5. Style: Format, length, tone
6. Quality Bar: Success criteria

Return as JSON with keys: role, context, task, framework, style, quality_bar
"""

        response = await asyncio.to_thread(
            self.model.generate_content,
            system_prompt,
            generation_config=genai.GenerationConfig(temperature=0.3)
        )

        try:
            # Parse JSON from response
            import json
            return json.loads(response.text)
        except:
            return {}
