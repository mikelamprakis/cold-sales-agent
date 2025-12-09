"""Agent that picks the best cold sales email from multiple options."""

from cold_sales_agent.agents.base.agent import Agent
from cold_sales_agent.config.settings import Settings
from cold_sales_agent.prompts.prompts import get_sales_picker_agent_prompt


class SalesPickerAgent(Agent):
    """Agent that picks the best cold sales email from multiple options."""
    
    def __init__(self, settings: Settings):
        super().__init__(name="Sales Picker", instructions=get_sales_picker_agent_prompt(), model=settings.model)

