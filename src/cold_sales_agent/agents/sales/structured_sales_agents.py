"""Enhanced sales agents with structured outputs and guardrails."""

from cold_sales_agent.agents.base.agent import Agent
from cold_sales_agent.config.settings import Settings
from cold_sales_agent.models.structured_outputs import EmailAnalysis, EmailSubject, SalesEmail
from cold_sales_agent.prompts.prompts import (
    get_busy_sales_agent_prompt,
    get_email_analyzer_prompt,
    get_engaging_sales_agent_prompt,
    get_professional_sales_agent_prompt,
    get_subject_writer_prompt,
)


class StructuredProfessionalSalesAgent(Agent):
    """Professional sales agent with structured email output."""
    
    def __init__(self, settings: Settings, guardrails: list = None):
        super().__init__(name="Professional Sales Agent (Structured)", instructions=get_professional_sales_agent_prompt(), model=settings.model, output_type=SalesEmail, input_guardrails=guardrails or [])


class StructuredEngagingSalesAgent(Agent):
    """Engaging sales agent with structured email output."""
    
    def __init__(self, settings: Settings, guardrails: list = None):
        super().__init__(name="Engaging Sales Agent (Structured)", instructions=get_engaging_sales_agent_prompt(), model=settings.model, output_type=SalesEmail, input_guardrails=guardrails or [])


class StructuredBusySalesAgent(Agent):
    """Busy executive sales agent with structured email output."""
    
    def __init__(self, settings: Settings, guardrails: list = None):
        super().__init__(name="Busy Sales Agent (Structured)", instructions=get_busy_sales_agent_prompt(), model=settings.model, output_type=SalesEmail, input_guardrails=guardrails or [])


class EmailAnalyzerAgent(Agent):
    """Agent that analyzes and evaluates email effectiveness."""
    
    def __init__(self, settings: Settings, guardrails: list = None):
        super().__init__(name="Email Analyzer", instructions=get_email_analyzer_prompt(), model=settings.model, output_type=EmailAnalysis, input_guardrails=guardrails or [])


class StructuredSubjectWriterAgent(Agent):
    """Agent that generates structured email subjects with alternatives."""
    
    def __init__(self, settings: Settings, guardrails: list = None):
        super().__init__(name="Subject Writer (Structured)", instructions=get_subject_writer_prompt(), model=settings.model, output_type=EmailSubject, input_guardrails=guardrails or [])
