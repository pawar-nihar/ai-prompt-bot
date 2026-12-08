#!/usr/bin/env python3
"""Test suite for AI Prompt Generator Bot"""

import asyncio
import os
import sys
from dotenv import load_dotenv

load_dotenv()

def test_env():
    """Test environment setup"""
    print("Testing environment...")
    required = ['TELEGRAM_BOT_TOKEN', 'GEMINI_API_KEYS', 'SUPABASE_URL', 'SUPABASE_ANON_KEY']
    missing = [r for r in required if not os.getenv(r)]
    if missing:
        print(f"❌ Missing: {missing}")
        return False
    print("✅ All environment variables set")
    return True

def test_database():
    """Test database connection"""
    print("\nTesting database connection...")
    try:
        from database import Database
        db = Database()
        asyncio.run(db.get_prompt_templates("ai_ml_engineering"))
        print("✅ Database connection OK")
        return True
    except Exception as e:
        print(f"❌ Database error: {e}")
        return False

def test_gemini():
    """Test Gemini API"""
    print("\nTesting Gemini API...")
    try:
        from gemini_client import GeminiClient
        client = GeminiClient()
        print("✅ Gemini client initialized")
        return True
    except Exception as e:
        print(f"❌ Gemini error: {e}")
        return False

async def test_prompt_generation():
    """Test full prompt generation flow"""
    print("\nTesting prompt generation...")
    from database import Database
    from gemini_client import GeminiClient

    db = Database()
    llm = GeminiClient()

    query = "generate prompt for ppt on ai trends for executives"
    domain = db.detect_domain(query)
    templates = db.get_prompt_templates(domain)

    if not templates:
        print("❌ No templates found")
        return False

    template = templates[0]

    context = {
        "task": query,
        "audience": "executives",
        "length": "comprehensive",
        "intent": "inform and inspire",
        "goal": "success",
        "domain": domain,
        "format": "structured text",
        "tone": "professional",
        "wordcount": "flexible",
        "keywords": "ai, gpt, claude, 2024 trends",
        "hook": "Attention-grabbing opening",
        "date": "2024"
    }

    try:
        result = await llm.generate_prompt(template["prompt_structure"], context)
        print(f"✅ Generated prompt: {result[:100]}...")
        return True
    except Exception as e:
        print(f"❌ Generation error: {e}")
        return False

def run_tests():
    """Run all tests"""
    print("=" * 50)
    print("AI Prompt Generator - Test Suite")
    print("=" * 50)

    results = []
    results.append(("Environment", test_env()))
    results.append(("Database", test_database()))
    results.append(("Gemini", test_gemini()))
    results.append(("Prompt Generation", asyncio.run(test_prompt_generation())))

    print("\n" + "=" * 50)
    print("Test Results:")
    print("=" * 50)
    for name, passed in results:
        status = "✅ PASS" if passed else "❌ FAIL"
        print(f"{name}: {status}")

    all_passed = all(r[1] for r in results)
    print("\n" + "=" * 50)
    if all_passed:
        print("🎉 All tests passed! Bot is ready to run.")
    else:
        print("⚠️  Some tests failed. Check configuration.")
    return all_passed

if __name__ == "__main__":
    success = run_tests()
    sys.exit(0 if success else 1)