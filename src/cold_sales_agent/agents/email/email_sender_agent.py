"""Agent that sends emails."""

from cold_sales_agent.agents.base.agent import Agent
from cold_sales_agent.config.settings import Settings
from cold_sales_agent.prompts.prompts import get_html_email_sender_prompt


class HTMLEmailSenderAgent(Agent):
    def __init__(self, settings: Settings, email_tools):
        send_html_tool = self._create_send_html_email_tool(email_tools)

        super().__init__(name="HTML Email Sender", instructions=get_html_email_sender_prompt(), model=settings.model, tools=[send_html_tool])
        self.email_tools = email_tools
    
    @staticmethod
    def _create_send_html_email_tool(email_tools):
        """Create the send HTML email tool as a plain function."""
        def send_html_email(subject: str, html_body: str) -> dict:
            """Send out an email with the given subject and HTML body to all sales prospects."""
            return email_tools.send_html_email(html_body, subject)
        # Add metadata to the function (no decorator needed)
        send_html_email.__name__ = "send_html_email"
        send_html_email.__doc__ = "Send out an email with the given subject and HTML body to all sales prospects."
        return send_html_email
