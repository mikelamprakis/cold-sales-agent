"""Research tool agents for gathering prospect information."""

from cold_sales_agent.agents.base.agent import Agent
from cold_sales_agent.config.settings import Settings
from cold_sales_agent.prompts.prompts import (
    get_competitor_analyzer_prompt,
    get_company_website_analyzer_prompt,
    get_linkedin_company_analyzer_prompt,
    get_news_and_press_analyzer_prompt,
)


class CompanyWebsiteAnalyzer(Agent):
    """Analyzes company website for key information."""
    def __init__(self, settings: Settings):
        super().__init__(name="Company Website Analyzer", instructions=get_company_website_analyzer_prompt(), model=settings.model)


class LinkedInCompanyAnalyzer(Agent):
    """Extracts company information from LinkedIn."""
    def __init__(self, settings: Settings):
        super().__init__(name="LinkedIn Company Analyzer", instructions=get_linkedin_company_analyzer_prompt(), model=settings.model)


class NewsAndPressAnalyzer(Agent):
    """Finds and analyzes recent news about the company."""
    def __init__(self, settings: Settings):
        super().__init__(name="News and Press Analyzer", instructions=get_news_and_press_analyzer_prompt(), model=settings.model)


class CompetitorAnalyzer(Agent):
    """Analyzes company's competitive landscape."""
    def __init__(self, settings: Settings):
        super().__init__(name="Competitor Analyzer", instructions=get_competitor_analyzer_prompt(), model=settings.model)

