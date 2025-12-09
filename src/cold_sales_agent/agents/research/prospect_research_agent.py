"""Prospect Research Agent - Agent-of-Agents pattern implementation."""

from typing import Any, Optional

from cold_sales_agent.agents.base.agent import Agent
from cold_sales_agent.agents.base.llm_client import LLMClient
from cold_sales_agent.config.settings import Settings
from cold_sales_agent.models.structured_outputs import ProspectResearch
from cold_sales_agent.prompts.prompts import get_prospect_research_agent_prompt

from cold_sales_agent.agents.research.research_tools import (
    CompanyWebsiteAnalyzer,
    CompetitorAnalyzer,
    LinkedInCompanyAnalyzer,
    NewsAndPressAnalyzer,
)


class ProspectResearchAgent(Agent):
    """
    Agent-of-Agents pattern: Orchestrates research tools dynamically.
    
    This agent demonstrates the agent-of-agents pattern where:
    - AI decides which research sources to check
    - AI decides the order of research
    - AI decides when it has enough information
    - AI can call the same tool multiple times if needed
    
    Contrast with manual orchestration (email pipeline) where:
    - Developer decides the exact sequence
    - Same steps execute every time
    - No dynamic decision-making
    """
    website_analyzer: CompanyWebsiteAnalyzer
    linkedin_analyzer: LinkedInCompanyAnalyzer
    news_analyzer: NewsAndPressAnalyzer
    competitor_analyzer: CompetitorAnalyzer
    
    def __init__(self, settings: Settings, runner: Optional[LLMClient] = None) -> None:
        # Initialize research tool agents
        self.website_analyzer = CompanyWebsiteAnalyzer(settings)
        self.linkedin_analyzer = LinkedInCompanyAnalyzer(settings)
        self.news_analyzer = NewsAndPressAnalyzer(settings)
        self.competitor_analyzer = CompetitorAnalyzer(settings)
        
        # Convert agents to tools - THIS IS WHERE agent-of-agents HAPPENS!
        # Pass runner instance so tools use the same cached client
        tools = [
            self.website_analyzer.as_tool(
                tool_name="analyze_company_website",
                tool_description="Analyze the company's website to extract business information, "
                                "products/services, technology stack, and company culture. "
                                "Use this first to get foundational company info.",
                runner=runner
            ),
            self.linkedin_analyzer.as_tool(
                tool_name="analyze_linkedin_profile",
                tool_description="Analyze the company's LinkedIn page for employee count, "
                                "growth trends, recent posts, key executives, and company culture. "
                                "Use this to understand company size and momentum.",
                runner=runner
            ),
            self.news_analyzer.as_tool(
                tool_name="analyze_recent_news",
                tool_description="Search for and analyze recent news about the company including "
                                "funding, product launches, expansions, or challenges. "
                                "Use this to find timely hooks for outreach.",
                runner=runner
            ),
            self.competitor_analyzer.as_tool(
                tool_name="analyze_competitive_position",
                tool_description="Analyze the company's competitive landscape and market position. "
                                "Use this to understand how SOC2 compliance affects their competitive strategy.",
                runner=runner
            )
        ]
        
        super().__init__(name="Prospect Research Agent", instructions=get_prospect_research_agent_prompt(), model=settings.model, output_type=ProspectResearch, tools=tools)

