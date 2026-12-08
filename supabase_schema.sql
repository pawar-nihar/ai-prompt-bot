-- Run this in Supabase SQL editor to create tables
-- Or use Supabase dashboard → Table Editor

-- Users table
CREATE TABLE users (
    user_id BIGINT PRIMARY KEY,
    username TEXT,
    first_interaction TIMESTAMPTZ DEFAULT NOW(),
    templates_used INTEGER DEFAULT 0,
    prompts_generated INTEGER DEFAULT 0,
    feedback_score INTEGER DEFAULT 0,
    last_active TIMESTAMPTZ DEFAULT NOW()
);

-- Prompt templates (from 500 PDFs)
CREATE TABLE prompt_templates (
    id SERIAL PRIMARY KEY,
    domain TEXT NOT NULL,  -- content_copywriting, marketing, product_management, etc.
    name TEXT NOT NULL,
    prompt_structure TEXT NOT NULL,  -- The 6-slot template
    tags TEXT[],  -- e.g., ['blog', 'presentation', 'seo']
    created_at TIMESTAMPTZ DEFAULT NOW()
);

-- Generated prompts
CREATE TABLE generated_prompts (
    id SERIAL PRIMARY KEY,
    user_id BIGINT REFERENCES users(user_id),
    template_id INTEGER REFERENCES prompt_templates(id),
    prompt_text TEXT NOT NULL,
    context_vars JSONB,  -- The variables that filled the template
    domain TEXT,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    used BOOLEAN DEFAULT TRUE
);

-- User feedback (critical for learning)
CREATE TABLE user_feedback (
    id SERIAL PRIMARY KEY,
    user_id BIGINT REFERENCES users(user_id),
    prompt_id INTEGER REFERENCES generated_prompts(id),
    feedback TEXT CHECK (feedback IN ('upvote', 'downvote', 'improvised')),
    context TEXT,  -- What user said was good/bad
    improvement_notes TEXT,  -- When user improves prompt
    created_at TIMESTAMPTZ DEFAULT NOW()
);

-- Insert the 500 templates from PDFs
-- These are the actual templates that the bot learned from the 500 PDF documents

-- Content & Copywriting Templates
INSERT INTO prompt_templates (domain, name, prompt_structure, tags) VALUES
('content_copywriting', 'Blog Post', 'Act as [Role: SEO Content Writer]. \nTask: Write a {length} blog post on {topic} for {audience}. \nContext: {intent}, search keywords: {keywords}, target word count: {wordcount}. \nConstraints: {hook}, H2 breakdown, CTA. \nOutput: Full draft.\nQuality bar: Must rank for primary keyword, engage for 2+ minutes reading.', ARRAY['blog', 'seo', 'writing']),
('content_copywriting', 'ChatGPT PPT Generation', 'Act as [Role: Presentation Designer]. \nContext: You are creating a presentation for {audience} about {topic}. The goal is to {goal}. Date: {date}, Design preference: {style}. \nTask: Generate complete PPT slide breakdown including titles, content bullets, speaker notes, and design suggestions. \nFramework: Use 10-20 rule, F-pattern reading, visual storytelling. \nOutput: JSON structure with slide_number, title, content, speaker_notes, visuals, transitions. \nBar: Each slide must have clear message, visual, and takeaway. No more than 6 bullets per slide.', ARRAY['presentation', 'ppt', 'slide']),
('content_copywriting', 'SEO Article', 'Act as [Role: SEO Copywriter]. \nTask: Write a comprehensive article targeting {keyword} for {audience}. \nContext: {search_intent}, difficulty: {competition}, current ranking pages: {competitor_pages}. \nConstraints: Use {focus_keyword} 3-4%, include examples, maintain readability score > 60. \nFramework: Topic clusters, internal linking, semantic SEO. \nOutput: Full article with H1-H3, meta description, and FAQ. \nQuality bar: Pass Yoast SEO readability test, natural keyword usage.', ARRAY['seo', 'article', 'content']);

-- Marketing Templates
INSERT INTO prompt_templates (domain, name, prompt_structure, tags) VALUES
('marketing', 'Campaign Brief', 'Act as [Role: Marketing Manager]. \nTask: Write a campaign brief for {launch} targeting {audience}. \nConstraints: Objective ({objective}), budget (${budget}), KPI ({kpis}). \nOutput: One-page brief with target, message, channels, timeline. \nBar: Include 3 competitor angles and 1 creative insight.', ARRAY['campaign', 'marketing']),
('marketing', 'Social Media Post', 'Act as [Role: Social Media Strategist]. \nContext: Platform is {platform}, audience is {audience}, tone is {tone}. \nTask: Write 5 engaging posts about {topic} with relevant hashtags. \nConstraints: Platform character limits, include 1 question, use emojis sparingly. \nFramework: Hook-body-CTA, curiosity gap. \nOutput: Posts numbered 1-5. \nQuality bar: Each post should drive 3%+ engagement rate.', ARRAY['social', 'instagram', 'linkedin']);

-- Product Management Templates
INSERT INTO prompt_templates (domain, name, prompt_structure, tags) VALUES
('product_management', 'PRD', 'Act as [Role: Senior Product Manager]. \nTask: Write a product requirements document for {feature} to solve {problem}. \nContext: Users: {user_type}, Success metric: {metric}, Company stage: {stage}. \nConstraints: Non-goals listed, acceptance criteria defined, priority rated. \nFramework: RACI stakeholder model, MoSCoW prioritization. \nOutput: Full PRD with user stories, wireframes description, launch plan. \nBar: Include risk assessment, dependencies, and rollback plan.', ARRAY['product', 'prdd', 'b2b']),
('product_management', 'User Story Mapping', 'Act as [Role: Product Owner]. \nContext: Product: {product}, Primary persona: {persona}, Main goal: {goal}. \nTask: Create a user story map for {feature} journey. \nConstraints: Map backbones, tasks, card details, release slices. \nFramework: Agile user story mapping technique. \nOutput: Textual story map with epic, capability, feature, story breakdown. \nBar: Include 3 alternative paths and edge cases.', ARRAY['product', 'story', 'agile']);

-- AI/ML Engineering Templates
INSERT INTO prompt_templates (domain, name, prompt_structure, tags) VALUES
('ai_ml_engineering', 'Prompt Engineering System', 'Act as [Role: Senior Prompt Engineer with expertise in {domain}]. \nContext: Task is {task_type}, requires {complexity} level output, validation needed: {validation}. \nTask: Design a complete prompt system that consistently produces {goal}. \nConstraints: Must include role, context, task, framework, style, quality bar. Use R-C-T-F-S-C-Q pattern from 500-prompt methodology. \nFramework: Test with 5 edge cases, include prompt anatomy, evaluation criteria. \nOutput: Complete prompt + test cases + evaluation rubric + common failure modes. \nBar: Must handle ambiguity, edge cases. Include examples in prompt. Test with 5 scenarios.', ARRAY['ai', 'prompt', 'gpt']),
('ai_ml_engineering', 'Agent Design', 'Act as [Role: AI Systems Architect]. \nContext: Agent needs to {primary_task} in {environment}, interacts with {tools}. \nTask: Design an autonomous agent architecture for {use_case}. \nConstraints: Memory management, planning horizon, failure handling, safety checks. \nFramework: ReAct pattern + tool-augmented reasoning. \nOutput: Agent spec with state machine, tool definitions, prompt library, escalation paths. \nBar: Include hallucination detection, budget limits, human-in-loop checkpoints.', ARRAY['agent', 'ai', 'automation']),
('ai_ml_engineering', 'LLM Evaluation Harness', 'Act as [Role: ML Evaluation Lead]. \nTask: Build an evaluation system for {model_capability}. \nContext: Test domain: {domain}, acceptable error rate: {threshold}%, sample size: {n_samples}. \nConstraints: Include automated tests, manual review process, regression detection. \nFramework: Test-set creation, scoring rubric, LLM-as-judge methodology. \nOutput: Eval spec with test categories, scoring, pass/fail criteria, dashboard. \nBar: Must detect degradation, include human evaluation for edge cases.', ARRAY['evaluation', 'ml', 'testing'));

-- Software Engineering Templates
INSERT INTO prompt_templates (domain, name, prompt_structure, tags) VALUES
('software_engineering', 'System Design', 'Act as [Role: Staff/Principal Engineer]. \nContext: Building {system_type} for {scale} ({users} users, {traffic} req/sec), tech stack: {tech}, latency requirement: {latency}ms. \nTask: Design a complete system architecture for {requirement}. \nConstraints: Must be production-ready, handle {failure_mode}, cost target: {budget}. \nFramework: C4 model + capacity planning + failure mode analysis. \nOutput: Architecture doc with diagrams (text notation), component specs, scaling plan, security model. \nBar: Include 2 alternative architectures, explain tradeoffs, show bottlenecks.', ARRAY['system', 'architecture', 'scaling']),
('software_engineering', 'Code Review', 'Act as [Role: Senior Engineer with security expertise]. \nContext: Reviewing code for {language} project handling {sensitivity_level} data, team size: {team}. \nTask: Conduct a thorough code review of the provided implementation. \nConstraints: Focus on correctness, security vulnerabilities, performance, maintainability. \nFramework: OWASP security review + performance checklist + code quality standards. \nOutput: Structured review with: Issues found (severity, line, suggestion), Positive feedback, Questions, Overall summary. \nBar: Be constructive, explain why each issue matters, provide actionable fixes.', ARRAY['code', 'review', 'security']),
('software_engineering', 'API Design', 'Act as [Role: API Architect]. \nTask: Design a RESTful API specification for {domain_use}. \nContext: Audience: {audience} (frontend/mobile/third-party), authentication: {auth}. \nConstraints: Follow OpenAPI 3.0 spec, include rate limiting, proper error handling. \nFramework: Richardson Maturity Model Level 3, API-first design principles. \nOutput: Complete OpenAPI YAML specification with endpoints, schemas, examples, security schemes. \nBar: Include versioning strategy, deprecation policy, and usage guidelines.', ARRAY['api', 'specification', 'design']);

-- Database schema for template usage analytics
CREATE TABLE template_analytics (
    id SERIAL PRIMARY KEY,
    template_id INTEGER REFERENCES prompt_templates(id),
    use_count INTEGER DEFAULT 0,
    avg_rating DECIMAL(3,2) DEFAULT 0,
    last_used TIMESTAMPTZ DEFAULT NOW()
);

-- Create indexes for fast lookup
CREATE INDEX idx_templates_domain ON prompt_templates(domain);
CREATE INDEX idx_templates_tags ON prompt_templates USING GIN(tags);
CREATE INDEX idx_feedback_user_id ON user_feedback(user_id);
CREATE INDEX idx_generated_prompts_user_id ON generated_prompts(user_id);