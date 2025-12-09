"""Agent that writes compelling email subjects."""

from cold_sales_agent.agents.base.agent import Agent
from cold_sales_agent.config.settings import Settings
from cold_sales_agent.prompts.prompts import get_legacy_subject_writer_prompt


class SubjectWriterAgent(Agent):
    """Agent that writes compelling email subjects."""
    
    def __init__(self, settings: Settings):
        super().__init__(name="Email Subject Writer", instructions=get_legacy_subject_writer_prompt(), model=settings.model)

