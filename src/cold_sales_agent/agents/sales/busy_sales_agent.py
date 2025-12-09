"""Busy sales agent that writes concise, to-the-point cold emails."""

from cold_sales_agent.agents.base.agent import Agent
from cold_sales_agent.config.settings import Settings
from cold_sales_agent.prompts.prompts import get_legacy_busy_sales_agent_prompt


class BusySalesAgent(Agent):
    """Busy sales agent that writes concise, to-the-point cold emails."""
    
    def __init__(self, settings: Settings):
        super().__init__(name="Busy Sales Agent", instructions=get_legacy_busy_sales_agent_prompt(), model=settings.model)

