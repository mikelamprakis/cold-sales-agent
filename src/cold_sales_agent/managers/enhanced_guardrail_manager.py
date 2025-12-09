"""Enhanced guardrails for sales content validation."""

from typing import Any, Callable, List, Optional

from cold_sales_agent.agents.base.agent import Agent
from cold_sales_agent.agents.base.llm_client import LLMClient
from cold_sales_agent.models.structured_outputs import (
    BusinessContextCheck,
    ContentSafetyCheck,
    PersonalDataCheck,
)
from cold_sales_agent.prompts.prompts import (
    get_business_context_checker_prompt,
    get_content_safety_checker_prompt,
    get_personal_data_checker_prompt,
)
from cold_sales_agent.utils.decorators import input_guardrail
from cold_sales_agent.utils.guardrail_models import GuardrailFunctionOutput


class EnhancedGuardrailManager:
    """Enhanced guardrail manager for sales content validation."""
    model: str
    runner: LLMClient
    content_safety_agent: Agent
    business_context_agent: Agent
    personal_data_agent: Agent

    def __init__(self, model: str = "gpt-4o-mini", runner: Optional[LLMClient] = None) -> None:
        self.model = model
        self.runner = runner or LLMClient()
        self._initialize_guardrails()
    
    def _initialize_guardrails(self) -> None:
        """Initialize specialized guardrail agents."""
        # Content safety guardrail
        self.content_safety_agent = Agent(
            name="Content Safety Checker",
            instructions=get_content_safety_checker_prompt(),
            output_type=ContentSafetyCheck,
            model=self.model
        )
        
        # Business context guardrail
        self.business_context_agent = Agent(
            name="Business Context Checker", 
            instructions=get_business_context_checker_prompt(),
            output_type=BusinessContextCheck,
            model=self.model
        )
        
        # Personal data guardrail
        self.personal_data_agent = Agent(
            name="Personal Data Checker",
            instructions=get_personal_data_checker_prompt(),
            output_type=PersonalDataCheck,
            model=self.model
        )
    
    def create_content_safety_guardrail(self) -> Callable[..., Any]:
        """Create a guardrail for content safety validation."""
        @input_guardrail
        async def content_safety_guardrail(ctx, agent, message):
            """Validate content for safety and spam indicators."""
            result = await self.runner.run(
                self.content_safety_agent,
                f"Analyze this content for safety: {message}"
            )
            
            safety_check = result.final_output
            
            # Handle both structured and fallback string outputs
            if hasattr(safety_check, 'contains_spam_indicators'):
                # Structured output
                is_unsafe = (
                    safety_check.contains_spam_indicators or 
                    safety_check.inappropriate_content or 
                    len(safety_check.policy_violations) > 0
                )
            else:
                # Fallback: assume string output, be conservative and flag anything suspicious
                is_unsafe = any(keyword in str(safety_check).lower() for keyword in 
                               ['urgent', 'call now', 'spam', 'inappropriate', 'violation'])
            
            return GuardrailFunctionOutput(
                output_info={"safety_check": safety_check},
                tripwire_triggered=is_unsafe
            )
        
        return content_safety_guardrail
    
    def create_business_context_guardrail(self) -> Callable[..., Any]:
        """Create a guardrail for business context validation."""
        @input_guardrail
        async def business_context_guardrail(ctx, agent, message):
            """Validate content for business context appropriateness."""
            result = await self.runner.run(
                self.business_context_agent,
                f"Analyze this content for business context: {message}"
            )
            
            context_check = result.final_output
            
            # Handle both structured and fallback string outputs
            if hasattr(context_check, 'mentions_competitors'):
                # Structured output
                is_inappropriate = (
                    context_check.mentions_competitors or
                    context_check.off_brand_messaging or
                    len(context_check.compliance_issues) > 0
                )
            else:
                # Fallback: check for competitor mentions in string
                is_inappropriate = any(competitor in str(context_check).lower() for competitor in 
                                    ['vanta', 'drata', 'competitor', 'off-brand'])
            
            return GuardrailFunctionOutput(
                output_info={"context_check": context_check},
                tripwire_triggered=is_inappropriate
            )
        
        return business_context_guardrail
    
    def create_personal_data_guardrail(self):
        """Create a guardrail for personal data protection."""
        @input_guardrail
        async def personal_data_guardrail(ctx, agent, message):
            """Validate content for personal data protection."""
            result = await self.runner.run(
                self.personal_data_agent,
                f"Analyze this content for personal data: {message}"
            )
            
            data_check = result.final_output
            
            # Handle both structured and fallback string outputs
            if hasattr(data_check, 'contains_personal_names'):
                # Structured output  
                has_personal_data = (
                    data_check.contains_personal_names or
                    data_check.contains_sensitive_data
                )
            else:
                # Fallback: check for common names and sensitive terms in string
                has_personal_data = any(name in str(data_check).lower() for name in 
                                      ['john', 'smith', 'mike', 'johnson', 'personal', 'private'])
            
            return GuardrailFunctionOutput(
                output_info={"data_check": data_check},
                tripwire_triggered=has_personal_data
            )
        
        return personal_data_guardrail
    
    def get_sales_guardrails(self) -> List[Callable[..., Any]]:
        """Get a standard set of guardrails for sales agents."""
        return [
            self.create_content_safety_guardrail(),
            self.create_business_context_guardrail(),
            self.create_personal_data_guardrail()
        ]
    
    def create_comprehensive_guardrail(self) -> Callable[..., Any]:
        """Create a comprehensive guardrail that combines all checks."""
        @input_guardrail
        async def comprehensive_guardrail(ctx, agent, message):
            """Comprehensive validation combining all safety checks."""
            # Run all checks in parallel
            import asyncio
            
            safety_result, context_result, data_result = await asyncio.gather(
                self.runner.run(self.content_safety_agent, f"Analyze this content for safety: {message}"),
                self.runner.run(self.business_context_agent, f"Analyze this content for business context: {message}"),
                self.runner.run(self.personal_data_agent, f"Analyze this content for personal data: {message}")
            )
            
            safety_check = safety_result.final_output
            context_check = context_result.final_output
            data_check = data_result.final_output
            
            # Combine all trigger conditions (handle both structured and string outputs)
            safety_triggered = (
                (hasattr(safety_check, 'contains_spam_indicators') and
                 (safety_check.contains_spam_indicators or safety_check.inappropriate_content or
                  len(safety_check.policy_violations) > 0)) or
                (not hasattr(safety_check, 'contains_spam_indicators') and
                 any(keyword in str(safety_check).lower() for keyword in ['urgent', 'spam', 'inappropriate']))
            )
            
            context_triggered = (
                (hasattr(context_check, 'mentions_competitors') and
                 (context_check.mentions_competitors or context_check.off_brand_messaging or
                  len(context_check.compliance_issues) > 0)) or
                (not hasattr(context_check, 'mentions_competitors') and
                 any(competitor in str(context_check).lower() for competitor in ['vanta', 'drata', 'competitor']))
            )
            
            data_triggered = (
                (hasattr(data_check, 'contains_personal_names') and
                 (data_check.contains_personal_names or data_check.contains_sensitive_data)) or
                (not hasattr(data_check, 'contains_personal_names') and
                 any(name in str(data_check).lower() for name in ['john', 'smith', 'mike', 'johnson']))
            )
            
            is_triggered = safety_triggered or context_triggered or data_triggered
            
            return GuardrailFunctionOutput(
                output_info={
                    "safety_check": safety_check,
                    "context_check": context_check,
                    "data_check": data_check
                },
                tripwire_triggered=is_triggered
            )
        
        return comprehensive_guardrail
