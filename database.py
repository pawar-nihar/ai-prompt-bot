import os
import re
import logging

logger = logging.getLogger(__name__)

# Order matters: when two domains score the same, the one listed first wins.
DOMAINS = {
    "presentation": {
        "label": "Presentation / Slides",
        "role": "a world-class presentation designer and storytelling coach",
        "focus": "slide-by-slide structure, titles, short on-slide copy, visual ideas, speaker notes, narrative flow",
        "keywords": [
            "ppt", "pptx", "powerpoint", "presentation", "presentations", "slide",
            "slides", "slide deck", "deck", "pitch deck", "keynote", "google slides",
        ],
    },
    "social_media": {
        "label": "Social Media & Video",
        "role": "a viral social media strategist and short-form video scriptwriter",
        "focus": "hooks, captions, hashtags, posting format, platform best practices, audience engagement, calls to action",
        "keywords": [
            "instagram", "reel", "reels", "youtube", "shorts", "tiktok", "facebook",
            "twitter", "linkedin", "hashtag", "hashtags", "caption", "captions",
            "social media", "thumbnail", "tweet", "video script", "youtube script",
            "content calendar", "viral",
        ],
    },
    "coding": {
        "label": "Coding & Tech",
        "role": "a senior software engineer and technical mentor",
        "focus": "requirements, tech stack, step-by-step implementation, clean working code, error handling, testing, edge cases",
        "keywords": [
            "code", "coding", "python", "javascript", "java", "html", "css", "react",
            "api", "bug", "debug", "error", "function", "sql", "database", "app",
            "website", "android", "flutter", "kotlin", "algorithm", "program",
            "programming", "github", "docker", "backend", "frontend", "json",
            "typescript", "node", "django", "flask", "firebase", "deploy", "regex",
            "software", "developer", "telegram bot", "chatbot",
        ],
    },
    "marketing": {
        "label": "Marketing & Sales",
        "role": "a senior growth marketer and conversion copywriter",
        "focus": "target customer, value proposition, messaging, channels, offer, call to action, measurable results",
        "keywords": [
            "marketing", "seo", "ads", "ad copy", "advertising", "campaign", "brand",
            "branding", "email marketing", "newsletter", "sales copy", "landing page",
            "copywriting", "funnel", "lead generation", "leads", "promotion",
            "product description", "slogan", "tagline", "cold email", "facebook ads",
            "google ads", "conversion",
        ],
    },
    "business": {
        "label": "Business & Strategy",
        "role": "a seasoned business strategist and startup advisor",
        "focus": "goals, market and competitors, numbers and assumptions, risks, step-by-step action plan, success metrics",
        "keywords": [
            "business", "startup", "strategy", "business plan", "revenue", "profit",
            "pricing", "investor", "investors", "pitch", "market research", "swot",
            "competitor", "competitors", "customers", "sales", "management",
            "finance", "budget", "entrepreneur", "kpi", "okr", "proposal", "report",
            "operations", "hiring", "freelance", "clients",
        ],
    },
    "study": {
        "label": "Study & Learning",
        "role": "an expert teacher who explains things simply with examples",
        "focus": "learner level, clear explanations, examples, practice questions, summaries, memory tricks",
        "keywords": [
            "study", "exam", "exams", "homework", "assignment", "explain", "learn",
            "learning", "teach", "teacher", "student", "students", "syllabus",
            "lesson", "notes", "summary", "summarize", "quiz", "revise", "revision",
            "school", "college", "university", "thesis", "research paper", "class",
            "concept", "tutorial", "course", "math", "physics", "chemistry",
            "biology", "history",
        ],
    },
    "writing": {
        "label": "Writing & Content",
        "role": "an award-winning writer and editor",
        "focus": "purpose, reader, tone of voice, structure, key points, length, polish and clarity",
        "keywords": [
            "write", "blog", "article", "story", "poem", "email", "letter",
            "content", "copy", "translate", "rewrite", "proofread", "speech",
            "resume", "cv", "cover letter", "book", "novel", "lyrics", "paragraph",
        ],
    },
    "general": {
        "label": "General",
        "role": "a world-class expert in the exact topic of the request",
        "focus": "clear goal, useful context, step-by-step thinking, practical output, specific examples",
        "keywords": [],
    },
}

_PATTERNS = {
    name: [re.compile(r"\b" + re.escape(kw) + r"\b") for kw in info["keywords"]]
    for name, info in DOMAINS.items()
}


class Database:
    def __init__(self):
        # Clean proxy variables
        for p in ["http_proxy", "https_proxy", "HTTP_PROXY", "HTTPS_PROXY"]:
            os.environ.pop(p, None)

        self.url = os.getenv("SUPABASE_URL")
        self.key = os.getenv("SUPABASE_SERVICE_ROLE_KEY") or os.getenv("SUPABASE_ANON_KEY")
        self.client = None
        # The bot's core features do not need Supabase, so never crash because of it.
        try:
            from supabase import create_client

            if self.url and self.key:
                self.client = create_client(self.url, self.key)
        except Exception as e:
            logger.warning("Supabase unavailable, continuing without it: %s", e)

    # ---------- domain logic ----------

    def detect_domain(self, user_input: str) -> str:
        text = (user_input or "").lower()
        best_name, best_score = "general", 0
        for name in DOMAINS:  # dict order = tie-break priority
            score = sum(1 for pat in _PATTERNS[name] if pat.search(text))
            if score > best_score:
                best_name, best_score = name, score
        return best_name

    def get_domain_label(self, domain: str) -> str:
        return DOMAINS.get(domain, DOMAINS["general"])["label"]

    def get_prompt_templates(self, domain: str):
        info = DOMAINS.get(domain, DOMAINS["general"])
        # {task} and {audience} are filled in later by GeminiClient
        structure = (
            "Category: " + info["label"] + ". "
            "Expert role to assign to the AI: " + info["role"] + ". "
            "Things the prompt should cover: " + info["focus"] + ". "
            "User's request: {task}. "
            "Target audience: {audience}."
        )
        return [{"name": "Premium Prompt", "prompt_structure": structure}]

    # ---------- optional Supabase helpers ----------

    def store_user_feedback(self, user_id: int, prompt: str, feedback: str, context: str):
        if not self.client:
            return
        self.client.table("user_feedback").insert(
            {"user_id": user_id, "prompt": prompt, "feedback": feedback, "context": context}
        ).execute()

    def setup_user(self, user_id: int, username: str = None):
        if not self.client:
            return
        self.client.table("users").upsert(
            {"user_id": user_id, "username": username}, on_conflict="user_id"
        ).execute()
