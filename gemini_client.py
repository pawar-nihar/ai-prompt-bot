import os
import logging
from google import genai

logger = logging.getLogger(__name__)


class _SafeDict(dict):
    """Leaves unknown {placeholders} untouched instead of raising KeyError."""

    def __missing__(self, key):
        return "{" + key + "}"


class GeminiClient:
    def __init__(self):
        for p in ["http_proxy", "https_proxy", "HTTP_PROXY", "HTTPS_PROXY"]:
            os.environ.pop(p, None)

        # GEMINI_API_KEYS may hold one key or several separated by commas
        keys = [k.strip() for k in os.getenv("GEMINI_API_KEYS", "").split(",") if k.strip()]
        if not keys:
            raise RuntimeError("GEMINI_API_KEYS is missing or empty")

        self.clients = [genai.Client(api_key=k) for k in keys]
        self._next = 0
        # Older Gemini models get retired; set GEMINI_MODEL on Render to change without editing code
        self.model_name = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")

    def generate_prompt(self, template: str, context_vars: dict) -> str:
        """Blocking call. main_bot runs it in a thread via asyncio.to_thread."""
        brief = template.format_map(_SafeDict(context_vars))
        contents = (
            "You are an expert prompt engineer. Write ONE ready-to-paste prompt that the "
            "user will give to another AI assistant.\n"
            "The prompt must follow the R-C-T-F-S-C-Q structure with these labelled "
            "sections, in this order: Role, Context, Task, Format, Style, Constraints, Questions.\n"
            "Rules:\n"
            "- Output ONLY the finished prompt. No introduction, no closing remarks.\n"
            "- Plain text only. Do not use markdown symbols such as *, #, or backticks.\n"
            "- Do not mention any specific AI model names or version numbers.\n"
            "- Do not invent facts about the user. Use [square brackets] for details the user should fill in.\n"
            "- In the Questions section, list 2-3 short clarifying questions the other AI should ask first.\n"
            "- Keep the whole prompt under 350 words.\n\n"
            "Brief:\n" + brief
        )

        last_error = None
        # Try each API key once (simple rotation if one is rate-limited)
        for _ in range(len(self.clients)):
            client = self.clients[self._next]
            self._next = (self._next + 1) % len(self.clients)
            try:
                response = client.models.generate_content(
                    model=self.model_name, contents=contents
                )
                text = (response.text or "").strip()
                if text:
                    return text
                last_error = RuntimeError("Gemini returned an empty response")
            except Exception as e:
                logger.warning("Gemini call failed with one key: %s", e)
                last_error = e

        raise RuntimeError(f"Gemini request failed: {last_error}")
