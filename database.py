import os
from supabase import create_client, Client
from typing import List, Dict, Optional
import json

class Database:
    def __init__(self):
        self.url = os.getenv("SUPABASE_URL")
        self.key = os.getenv("SUPABASE_SERVICE_ROLE_KEY")
        self.client: Client = create_client(self.url, self.key)

    # Prompt templates from 500 PDFs - stored as domain-specific patterns
    def get_prompt_templates(self, domain: str) -> List[Dict]:
        """Get templates for a specific domain"""
        # This loads the 500 templates processed from PDFs
        # In production, these would be in Supabase tables
        templates = {
            "content_copywriting": [
                {
                    "name": "Blog Post",
                    "prompt_structure": "Act as [Role: SEO Content Writer]. \nTask: Write a {length} blog post on {topic} for {audience}. \nContext: {intent}, search keywords: {keywords}, target word count: {wordcount}. \nConstraints: {hook}, H2 breakdown, CTA. \nOutput: Full draft.\nQuality bar: Must rank for primary keyword, engage for 2+ minutes reading."
                },
                {
                    "name": "ChatGPT PPT Generation",
                    "prompt_structure": "Act as [Role: Presentation Designer]. \nContext: You are creating a presentation for {audience} about {topic}. The goal is to {goal}. Date: {date}, Design preference: {style}. \nTask: Generate complete PPT slide breakdown including titles, content bullets, speaker notes, and design suggestions. \nFramework: Use 10-20 rule (10-20-30 rule), F-pattern reading, visual storytelling. \nOutput: JSON structure with slide_number, title, content, speaker_notes, visuals, transitions. \nBar: Each slide must have clear message, visual, and takeaway. No more than 6 bullets per slide."
                }
            ],
            "marketing": [
                {
                    "name": "Campaign Brief",
                    "prompt_structure": "Act as [Role: Marketing Manager]. \nTask: Write a campaign brief for {launch} targeting {audience}. \nConstraints: Objective ({objective}), budget (${budget}), KPI ({kpis}). \nOutput: One-page brief with target, message, channels, timeline. \nBar: Include 3 competitor angles and 1 creative insight."
                }
            ],
            "product_management": [
                {
                    "name": "PRD",
                    "prompt_structure": "Act as [Role: Senior PM]. \nTask: Write a PRD for {feature} to solve {problem}. \nContext: {users}, {metrics}, {constraints}. \nConstraints: Non-goals listed, success metrics defined. \nOutput: Full PRD with user stories, acceptance criteria. \nBar: Include risk assessment and dependencies."
                }
            ],
            "ai_ml_engineering": [
                {
                    "name": "Prompt Engineering System",
                    "prompt_structure": "Act as [Role: Prompt Engineer]. \nTask: Design a prompt system for {task} involving {context}. \nConstraints: Role, constraints, examples, output schema, evals. \nFramework: Use R-C-T-F-S-C-Q pattern from 500-prompt methodology. \nOutput: Structured prompt + test cases + evaluation rubric. \nBar: Must handle edge cases and fail gracefully. Test with 5 scenarios."
                }
            ],
            "software_engineering": [
                {
                    "name": "System Design",
                    "prompt_structure": "Act as [Role: Staff Engineer]. \nTask: Design [system] for {scale} ({users} users, {traffic} req/sec). \nContext: {domain}, startup/series-a/enterprise, latency SLA: {latency}ms. \nConstraints: Must use {tech_stack}, {budget}, {timeline}. \nOutput: Design doc with diagrams, tradeoffs, bottlenecks. \nBar: Include failure modes and mitigation. Show 2 architecture alternatives."
                }
            ]
        }
        return templates.get(domain, templates["ai_ml_engineering"])  # Default to prompt engineering

    # User feedback storage
    async def store_user_feedback(self, user_id: int, prompt: str, feedback: str, context: str):
        """Store user feedback to improve future suggestions"""
        data = {
            "user_id": user_id,
            "prompt": prompt,
            "feedback": feedback,  # "upvote" or "downvote"
            "context": context,
            "created_at": "now()"
        }
        await self.client.table("user_feedback").insert(data).execute()

    # Template learning from 500 prompts
    async def load_500_prompts_structure(self):
        """Load the proven structure from 500 PDFs"""
        # The 500 prompts taught us this pattern works:
        structure = {
            "slots": ["Role", "Context", "Task", "Framework", "Style", "Quality_bar"],
            "domain_mapping": {
                "presentation": "content_copywriting",
                "ppt": "content_copywriting",
                "slide": "content_copywriting",
                "blog": "content_copywriting",
                "marketing": "marketing",
                "product": "product_management",
                "feature": "product_management",
                "system_design": "software_engineering",
                "ai": "ai_ml_engineering",
                "prompt": "ai_ml_engineering"
            },
            "best_practices": [
                "Always start with Role + perspective",
                "Include 2-3 concrete constraints",
                "Name specific frameworks (not generic)",
                "Define exact output format",
                "Add quality bar with self-check",
                "Use [bracketed] placeholders for customization"
            ]
        }
        return structure

    # Domain detection
    def detect_domain(self, user_input: str) -> str:
        """Map user input to the right domain"""
        keywords = user_input.lower()
        domain_map = {
            "content_copywriting": ["blog", "post", "article", "ppt", "slide", "presentation", "copy", "ad copy", "email", "newsletter"],
            "marketing": ["campaign", "ad", "social", "instagram", "facebook", "linkedin", "marketing"],
            "product_management": ["product", "feature", "roadmap", "pront", "user story", "spec"],
            "ai_ml_engineering": ["ai", "llm", "gpt", "claude", "gemini", "prompt", "agent", "ml"],
            "software_engineering": ["system", "api", "database", "architecture", "microservice", "design"],
            "customer_support": ["support", "ticket", "chatbot", "faq", "help"],
            "research": ["research", "literature", "study", "analysis", "data"],
            "education": ["lesson", "teach", "students", "curriculum", "education"],
            "finance": ["pricing", "investment", "revenue", "market", "business"],
            "healthcare": ["patient", "clinical", "medical", "health"]
        }

        for domain, words in domain_map.items():
            if any(word in keywords for word in words):
                return domain
        return "ai_ml_engineering"  # Default for prompt generation

    # User onboarding
    async def setup_user(self, user_id: int, username: str = None):
        """Initialize user in database"""
        data = {
            "user_id": user_id,
            "username": username,
            "first_interaction": "now()",
            "templates_used": 0,
            "prompts_generated": 0,
            "feedback_score": 0
        }
        await self.client.table("users").upsert(data, on_conflict="user_id").execute()
        return True

    # Context questions for learning
    def get_context_questions(self, domain: str) -> List[str]:
        """Ask user for missing context before generating"""
        base_questions = [
            "What's the main goal? (e.g., inform, persuade, inspire, teach)",
            "Who's the audience? (e.g., executives, students, team, public)",
            "What format do you need? (e.g., JSON, plain text, table)",
            "Any specific constraints? (word limit, framework to use, tone)",
            "Deadline or context? (e.g., tomorrow morning, next meeting)"
        ]

        domain_specific = {
            "content_copywriting": ["What's the primary keyword/topic?", "Target word count?"],
            "marketing": ["Target budget range?", "Preferred channels?"],
            "product_management": ["Success metric?", "Timeline?"],
            "ai_ml_engineering": ["Specific task type?", "Example inputs/outputs?"],
            "software_engineering": ["Scale requirement?", "Tech stack?"]
        }

        return base_questions[:3] + domain_specific.get(domain, [])[:2]