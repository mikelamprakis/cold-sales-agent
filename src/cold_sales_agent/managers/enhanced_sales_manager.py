"""Enhanced Sales manager with structured outputs and guardrails."""

import asyncio
from typing import Any, Dict, List, Optional

from cold_sales_agent.agents.base.llm_client import LLMClient
from cold_sales_agent.agents.base.result import Result
from cold_sales_agent.agents.email.email_sender_agent import HTMLEmailSenderAgent
from cold_sales_agent.agents.email.html_converter_agent import HTMLConverterAgent
from cold_sales_agent.agents.research.prospect_research_agent import ProspectResearchAgent
from cold_sales_agent.agents.sales.structured_sales_agents import (
    EmailAnalyzerAgent,
    StructuredBusySalesAgent,
    StructuredEngagingSalesAgent,
    StructuredProfessionalSalesAgent,
    StructuredSubjectWriterAgent,
)
from cold_sales_agent.config.settings import Settings
from cold_sales_agent.managers.enhanced_guardrail_manager import EnhancedGuardrailManager
from cold_sales_agent.models.structured_outputs import EmailAnalysis, EmailSubject, SalesEmail
from cold_sales_agent.prompts.prompts import (
    get_enhanced_email_prompt_template,
    get_research_prompt_template,
)
from cold_sales_agent.tools.email_tools import EmailTools
from cold_sales_agent.utils.logger import log, set_verbose, warn
from cold_sales_agent.utils.structured_output import extract_structured_output, extract_structured_outputs
from cold_sales_agent.utils.utils import trace


# Note: We use BOTH patterns:
# - Agent-of-agents (research): AI decides which tools to use
# - Manual orchestration (email): Fixed, predictable pipeline
class EnhancedSalesManager:
    """Enhanced sales manager with structured outputs and guardrails."""
    settings: Settings
    email_tools: EmailTools
    llm_client: LLMClient
    guardrail_manager: EnhancedGuardrailManager
    professional_agent: StructuredProfessionalSalesAgent
    engaging_agent: StructuredEngagingSalesAgent
    busy_agent: StructuredBusySalesAgent
    email_analyzer: EmailAnalyzerAgent
    subject_writer: StructuredSubjectWriterAgent
    html_converter: HTMLConverterAgent
    html_email_sender: HTMLEmailSenderAgent
    prospect_researcher: ProspectResearchAgent

    def __init__(self, settings: Settings, llm_client: LLMClient) -> None:
        """
        Initialize enhanced sales manager with guardrails and structured outputs.
        
        Args:
            settings: Settings object with configuration
            llm_client: LLMClient instance to use for agent execution
        """
        self.settings = settings
        self.email_tools = EmailTools(settings)
        self.llm_client = llm_client
        
        # Initialize guardrail manager with shared LLM client instance
        self.guardrail_manager = EnhancedGuardrailManager(settings.model, runner=self.llm_client)
        sales_guardrails = self.guardrail_manager.get_sales_guardrails()
        
        # Initialize structured sales agents with guardrails
        self.professional_agent = StructuredProfessionalSalesAgent(settings, sales_guardrails)
        self.engaging_agent = StructuredEngagingSalesAgent(settings, sales_guardrails)
        self.busy_agent = StructuredBusySalesAgent(settings, sales_guardrails)
        
        # Initialize analysis and processing agents
        self.email_analyzer = EmailAnalyzerAgent(settings, sales_guardrails)
        self.subject_writer = StructuredSubjectWriterAgent(settings, sales_guardrails)
        self.html_converter = HTMLConverterAgent(settings)
        self.html_email_sender = HTMLEmailSenderAgent(settings, self.email_tools)
        
        # Agent-of-agents pattern: Prospect research with dynamic tool selection
        self.prospect_researcher = ProspectResearchAgent(settings, runner=self.llm_client)


    async def send_structured_cold_email(
        self, 
        message: str, 
        verbose: bool = True,
        llm_client: Optional[LLMClient] = None
    ) -> Dict[str, Any]:
        """Send a cold email using structured outputs and enhanced analysis."""
        set_verbose(verbose)
        client = llm_client or self.llm_client
        
        with trace("Enhanced Automated SDR"):
            # Step 1: Generate structured emails from all agents
            log("📧 Generating email variations...", verbose_only=True)
            structured_emails: list[SalesEmail] = await self._generate_structured_emails(message, client)
            log(f"✅ Generated {len(structured_emails)} variations", verbose_only=True)

            # Step 2: Analyze all emails for effectiveness
            log("📊 Analyzing emails...", verbose_only=True)
            email_analyses: list[EmailAnalysis] = await self._analyze_emails(structured_emails, client)

            # Step 3: Select best email based on analysis
            best_email, best_analysis = self._select_best_structured_email(structured_emails, email_analyses)
            log(f"✅ Selected best email (score: {best_analysis.effectiveness_score}/10)", verbose_only=True)

            # Step 4: Generate structured subject with alternatives
            log("📝 Generating subject...", verbose_only=True)
            subject_result = await client.run(self.subject_writer, best_email.body)
            subject_data = subject_result.final_output
            
            # Use utility function to extract structured output with fallback
            subject_data = extract_structured_output(
                result=subject_result,
                expected_type=EmailSubject,
                fallback_factory=lambda raw: EmailSubject(
                    primary_subject=str(raw)[:100] + "..." if len(str(raw)) > 100 else str(raw),
                    alternative_subjects=[
                        "ComplAI: Streamline Your SOC2 Audit Process",
                        "Cut Your Audit Prep Time by 80% with AI",  
                        "From Weeks to Days: Automate Your SOC2 Compliance"
                    ],
                    subject_type="benefit",
                    predicted_open_rate=25
                )
            )
            primary_subject = subject_data.primary_subject
            predicted_open_rate = subject_data.predicted_open_rate

            # Step 5: Convert to HTML and send
            log("📤 Sending email...", verbose_only=True)
            html_result = await client.run(self.html_converter, best_email.body)
            html_body = html_result.final_output
            
            email_result = self.email_tools.send_html_email(html_body, primary_subject)
            log("✅ Email sent", verbose_only=True)

            # Return comprehensive results
            return {
                "status": "success" if email_result["status"] == "success" else "error",
                "selected_email": {
                    "subject": primary_subject,
                    "body": best_email.body,
                    "tone": best_email.tone,
                    "call_to_action": best_email.call_to_action,
                    "expected_response_rate": best_email.expected_response_rate
                },
                "analysis": {
                    "effectiveness_score": best_analysis.effectiveness_score,
                    "personalization_level": best_analysis.personalization_level,
                    "strengths": best_analysis.strengths,
                    "improvement_suggestions": best_analysis.improvement_suggestions
                },
                "subject_options": {
                    "primary": subject_data.primary_subject,
                    "alternatives": subject_data.alternative_subjects,
                    "predicted_open_rate": subject_data.predicted_open_rate,
                    "strategy": subject_data.subject_type
                },
                "all_generated_emails": [
                    {
                        "agent": "professional",
                        "email": structured_emails[0].__dict__,
                        "analysis": email_analyses[0].__dict__
                    },
                    {
                        "agent": "engaging", 
                        "email": structured_emails[1].__dict__,
                        "analysis": email_analyses[1].__dict__
                    },
                    {
                        "agent": "busy",
                        "email": structured_emails[2].__dict__,
                        "analysis": email_analyses[2].__dict__
                    }
                ],
                "email_result": email_result
            }

    async def _run_research_phase(
        self,
        company_name: str,
        target_role: str
    ) -> tuple[Result, Any]:
        """
        Execute the research phase using agent-of-agents pattern.
        
        Args:
            company_name: Name of the target company
            target_role: Role of the target contact
        
        Returns:
            Tuple of (research_result, prospect_data)
        """
        log("📚 Phase 1: Research (Agent-of-Agents)", verbose_only=True)
        research_prompt: str = get_research_prompt_template(company_name, target_role)
        research_result: Result = await self.llm_client.run(self.prospect_researcher, research_prompt)
        prospect_data = research_result.final_output
        log(f"✅ Research complete ({research_result.tool_calls_made} tools)", verbose_only=True)
        return research_result, prospect_data
    
    async def _run_email_generation_phase(
        self,
        target_role: str,
        company_name: str,
        research_summary: str,
        verbose: bool
    ) -> Dict[str, Any]:
        """
        Execute the email generation phase using manual orchestration.
        
        Args:
            target_role: Role of the target contact
            company_name: Name of the target company
            research_summary: Summary of research findings
            verbose: Enable verbose logging
        
        Returns:
            Email generation result dictionary
        """
        log("📧 Phase 2: Email Generation (Manual Orchestration)", verbose_only=True)
        
        # Enhance prompt with research data
        enhanced_prompt = get_enhanced_email_prompt_template(
            target_role=target_role,
            company_name=company_name,
            research_summary=research_summary
        )
        
        # Run the manual orchestration pipeline
        return await self.send_structured_cold_email(enhanced_prompt, verbose=verbose)

    async def send_personalized_cold_email(
        self, 
        company_name: str,
        target_role: str = "CTO",
        verbose: bool = True
    ) -> Dict[str, Any]:
        """
        HYBRID WORKFLOW: Combines BOTH agentic patterns.
        
        PATTERN 1 - Agent-of-Agents (Research Phase):
        - AI decides which research tools to use
        - AI decides the order and frequency
        - Dynamic, exploratory workflow
        
        PATTERN 2 - Manual Orchestration (Email Phase):
        - Fixed sequence: generate → analyze → select → send
        - Predictable, deterministic workflow
        
        Args:
            company_name: Name of the target company
            target_role: Role of the target contact (default: "CTO")
            verbose: Enable verbose logging
        
        This demonstrates when each pattern is appropriate.
        """
        set_verbose(verbose)
        
        with trace("Hybrid Agentic Workflow"):
            log(f"\n🎯 HYBRID WORKFLOW: {target_role} at {company_name}")

            # Phase 1: Research
            research_result, prospect_data = await self._run_research_phase(company_name, target_role)
            research_summary = self._get_research_summary(prospect_data, company_name)

            # Phase 2: Email Generation
            result: dict[str, Any] = await self._run_email_generation_phase(
                target_role, company_name, research_summary, verbose
            )
            
            # Enhance result with research metadata
            result = self._enhance_result(result, research_result, research_summary)
            
            log(f"\n✅ Workflow complete: {result['status']}")
            log(f"   Research: {result['research_phase']['tools_used']} tools | Email: {len(result['email_phase']['steps'])} steps", verbose_only=True)
            return result

    async def _generate_structured_emails(self, message: str, llm_client: Optional[LLMClient] = None) -> List[SalesEmail]:
        """Generate structured emails from all three sales agents."""
        client = llm_client or self.llm_client
        with trace("Structured email generation"):
            results = await asyncio.gather(
                client.run(self.professional_agent, message),
                client.run(self.engaging_agent, message),
                client.run(self.busy_agent, message),
            )
            
            # Use utility function to extract structured outputs with fallback
            emails: List[SalesEmail] = extract_structured_outputs(
                results=results,
                expected_type=SalesEmail
            )
            return emails

    async def _analyze_emails(self, emails: List[SalesEmail], llm_client: Optional[LLMClient] = None) -> List[EmailAnalysis]:
        """Analyze all emails for effectiveness."""
        client = llm_client or self.llm_client
        with trace("Email analysis"):
            analysis_results = await asyncio.gather(*[
                client.run(self.email_analyzer, email.body) for email in emails
            ])
            
            # Use utility function to extract structured outputs with fallback
            analyses: List[EmailAnalysis] = extract_structured_outputs(
                results=analysis_results,
                expected_type=EmailAnalysis
            )
            return analyses

    def _select_best_structured_email(self, emails: List[SalesEmail], analyses: List[EmailAnalysis]) -> tuple[SalesEmail, EmailAnalysis]:
        """Select the best email based on structured analysis."""
        # Score emails based on multiple factors
        scores = []
        for i, (email, analysis) in enumerate(zip(emails, analyses)):
            score = (
                analysis.effectiveness_score * 0.4 +
                email.expected_response_rate * 0.3 +
                (10 if analysis.personalization_level == "high" else 
                 7 if analysis.personalization_level == "medium" else 4) * 0.2 +
                (10 if analysis.has_call_to_action else 0) * 0.1
            )
            scores.append((score, i))
        
        # Select best scoring email
        best_score, best_idx = max(scores, key=lambda x: x[0])
        return emails[best_idx], analyses[best_idx]

    def _get_research_summary(self, prospect_data: Any, company_name: str) -> str:
        """Extract research insights for personalization."""
        if hasattr(prospect_data, 'company_overview'):
            # Structured output
            research_summary = f"""
                    Company: {company_name}
                    Overview: {prospect_data.company_overview}
                    Size: {prospect_data.company_size}
                    Industry: {prospect_data.industry}
                    
                    Key Pain Points:
                    {chr(10).join([f'- {p}' for p in prospect_data.key_pain_points])}
                    
                    Personalization Hooks:
                    {chr(10).join([f'- {p}' for p in prospect_data.personalization_opportunities])}
                    
                    Recommended Approach: {prospect_data.recommended_approach}
                    """
            if prospect_data.recent_hooks:
                research_summary += f"\nRecent News:\n{chr(10).join([f'- {h}' for h in prospect_data.recent_hooks])}"
        else:
            # Fallback to raw output
            research_summary = str(prospect_data)
        return research_summary

    def _enhance_result(self, result: dict[str, Any], research_result: Any, research_summary: str) -> dict[str, Any]:
        """Enhance results with research data."""
        result["pattern"] = "hybrid"
        result["research_phase"] = {
            "pattern": "agent-of-agents",
            "tools_used": research_result.tool_calls_made,
            "tool_names": research_result.tools_used if hasattr(research_result, 'tools_used') else [],
            "research_summary": research_summary
        }
        result["email_phase"] = {
            "pattern": "manual-orchestration",
            "steps": ["generate", "analyze", "select", "subject", "html", "send"]
        }
        return result


