#!/usr/bin/env python3
"""
Cold Sales Agent - Main Entrypoint

This demonstrates BOTH agentic patterns:
1. Agent-of-Agents: Prospect research (optional, controlled by USE_RESEARCH flag)
2. Manual Orchestration: Email generation (always runs)

Edit the configuration below and run!
"""

import asyncio
import sys
from pathlib import Path
from typing import Dict, Any, Optional
sys.path.insert(0, str(Path(__file__).parent.parent))
from cold_sales_agent.managers.enhanced_sales_manager import EnhancedSalesManager
from cold_sales_agent.config.settings import load_settings, Settings
from cold_sales_agent.config.model_manager import ModelManager
from cold_sales_agent.agents.base.llm_client import LLMClient
from cold_sales_agent.utils.logger import log, error, set_verbose, info


# Toggle research phase (agent-of-agents pattern)
USE_RESEARCH = True  # Set to False to skip research and use direct prompt

# If USE_RESEARCH = True, configure target company:
COMPANY_NAME = "Stripe"
TARGET_ROLE = "CTO"

# Model selection (optional - if None, uses MODEL from .env or settings)
# Available models depend on your API keys:
# - OpenAI: "gpt-4o-mini", "gpt-4o"
# - DeepSeek: "deepseek-chat" (requires DEEPSEEK_API_KEY)
# - Gemini: "gemini-2.0-flash" (requires GOOGLE_API_KEY)
# - Groq/Llama: "llama-3.3-70b-versatile" (requires GROQ_API_KEY)
MODEL = None  # Set to None to use default, or specify like "gpt-4o", "gpt-4o-mini", etc.

# If USE_RESEARCH = False, provide direct prompt:
DIRECT_PROMPT = """
Write a cold sales email for ComplAI, our SOC2 compliance automation platform.

Target: CTO at a 200-person SaaS company
Pain point: Manual audit preparation taking weeks of engineering time
Value prop: Reduce audit prep from weeks to days with AI automation
Goal: Schedule a 15-minute demo call
"""
# ============================================================================

async def main() -> None:
    """Main entrypoint for the cold sales agent."""
    set_verbose(True)  # Enable verbose logging for main entrypoint
    try:
        settings: Settings = load_settings()
        model_manager: ModelManager = ModelManager(settings)
        _log_initialization(settings, model_manager)

        # Create LLMClient from ModelManager and pass it directly
        llm_client: LLMClient = model_manager.get_llm_client()
        manager: EnhancedSalesManager = EnhancedSalesManager(settings, llm_client=llm_client)

        if USE_RESEARCH:
            result: Dict[str, Any] = await manager.send_personalized_cold_email(
                company_name=COMPANY_NAME, 
                target_role=TARGET_ROLE, 
                verbose=True
            )
        else:
            result = await manager.send_structured_cold_email(
                DIRECT_PROMPT, 
                verbose=True
            )
        
        _display_email_results(result)

    except Exception as e:
        error(f"{e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


def _log_initialization(settings: Settings, model_manager: ModelManager) -> None:
    """Log initialization information."""
    log("🚀 Cold Sales Agent")
    if USE_RESEARCH:
        log(f"🎯 Target: {TARGET_ROLE} at {COMPANY_NAME} (Hybrid Workflow)")
    else:
        log("📝 Manual Orchestration Only")

    log(f"📧 {settings.from_email} → {settings.to_email}", verbose_only=True)
    _log_available_models(model_manager, settings)

def _log_available_models(model_manager: ModelManager, settings: Settings) -> None:
    """Log available models and validate model selection."""
    try:
        available_models: list[str] = model_manager.get_available_models()
        log(f"🤖 Available models: {', '.join(available_models)}", verbose_only=True)

        # Validate model if specified
        if MODEL and not model_manager.has_model(MODEL):
            error(f"Model '{MODEL}' is not available. Available models: {', '.join(available_models)}")
            log(f"💡 Using default model: {settings.model}")
    except Exception as e:
        log(f"⚠️  Could not initialize ModelManager: {e}", verbose_only=True)

def _display_email_results(result: Dict[str, Any]) -> None:
    """Display email generation results."""
    selected: Dict[str, Any] = result["selected_email"]
    log(f"\n📧 Email: {selected['subject']}")
    log(f"   Tone: {selected['tone']} | Response Rate: {selected['expected_response_rate']}%")
    
    analysis: Dict[str, Any] = result["analysis"]
    log(f"📈 Score: {analysis['effectiveness_score']}/10 | Personalization: {analysis['personalization_level']}")
    
    _log_email_status(result)

def _log_email_status(result: Dict[str, Any]) -> None:
    """Log email sending status."""
    if result["status"] == "success":
        log("✅ Email sent successfully!")
    else:
        error_message: str = result.get('email_result', {}).get('message', 'Unknown error')
        error(f"Email failed: {error_message}")


if __name__ == "__main__":
    asyncio.run(main())
