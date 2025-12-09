"""Professional sales agent that writes formal, serious cold emails."""

from cold_sales_agent.agents.base.agent import Agent
from cold_sales_agent.config.settings import Settings
from cold_sales_agent.prompts.prompts import get_legacy_professional_sales_agent_prompt


class ProfessionalSalesAgent(Agent):
    """Professional sales agent that writes formal, serious cold emails."""
    
    def __init__(self, settings: Settings):
        super().__init__(name="Professional Sales Agent", instructions=get_legacy_professional_sales_agent_prompt(), model=settings.model)

