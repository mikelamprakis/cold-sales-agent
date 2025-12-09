"""Agent that converts text emails to HTML format."""

from cold_sales_agent.agents.base.agent import Agent
from cold_sales_agent.config.settings import Settings
from cold_sales_agent.prompts.prompts import get_html_converter_prompt


class HTMLConverterAgent(Agent):
    def __init__(self, settings: Settings):
        super().__init__(name="HTML Email Body Converter", instructions=get_html_converter_prompt(), model=settings.model)

