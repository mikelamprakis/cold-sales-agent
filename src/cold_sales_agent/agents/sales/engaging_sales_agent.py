"""Engaging sales agent that writes witty, engaging cold emails."""

from cold_sales_agent.agents.base.agent import Agent
from cold_sales_agent.config.settings import Settings
from cold_sales_agent.prompts.prompts import get_legacy_engaging_sales_agent_prompt


class EngagingSalesAgent(Agent):
    """Engaging sales agent that writes witty, engaging cold emails."""
    
    def __init__(self, settings: Settings):
        super().__init__(name="Engaging Sales Agent", instructions=get_legacy_engaging_sales_agent_prompt(), model=settings.model)

