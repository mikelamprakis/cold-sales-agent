"""Email sending tools for the cold sales agent system."""

import os
import smtplib
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from typing import Dict, Optional

from cold_sales_agent.config.settings import Settings

# Optional imports for different providers
try:
    import boto3
    from botocore.exceptions import ClientError
    SES_AVAILABLE = True
except ImportError:
    SES_AVAILABLE = False


class EmailTools:
    """Email sending functionality supporting SMTP and Amazon SES providers."""
    
    settings: Settings
    provider: str
    smtp_server: str
    smtp_port: int
    smtp_username: str
    smtp_password: Optional[str]
    
    def __init__(self, settings: Settings) -> None:
        """Initialize with settings."""
        self.settings = settings
        self.provider = getattr(settings, 'email_provider', 'smtp').lower()
        
        # Initialize provider-specific clients
        if self.provider == 'smtp':
            # SMTP settings
            self.smtp_server = getattr(settings, 'smtp_server', 'smtp.gmail.com')
            self.smtp_port = getattr(settings, 'smtp_port', 587)
            self.smtp_username = getattr(settings, 'smtp_username', settings.from_email)
            self.smtp_password = getattr(settings, 'smtp_password', None)
        else:
            self.smtp_server = ""
            self.smtp_port = 587
            self.smtp_username = ""
            self.smtp_password = None

    def send_html_email(self, html_body: str, subject: str) -> Dict[str, str]:
        """Send an HTML email using the configured provider."""
        if self.provider == 'smtp':
            return self._send_via_smtp(html_body, subject, is_html=True)
        else:
            return {
                "status": "error",
                "message": f"Unsupported email provider: {self.provider}"
            }

    def _send_via_smtp(self, body: str, subject: str, is_html: bool = False) -> Dict[str, str]:
        """Send email via SMTP (Gmail, etc.)."""
        try:
            # Create message
            msg = MIMEMultipart('alternative')
            msg['Subject'] = subject
            msg['From'] = self.settings.from_email
            msg['To'] = self.settings.to_email
            
            # Add body
            content_type = 'html' if is_html else 'plain'
            part = MIMEText(body, content_type)
            msg.attach(part)
            
            # Send email
            with smtplib.SMTP(self.smtp_server, self.smtp_port) as server:
                server.starttls()  # Enable security
                if self.smtp_password:
                    server.login(self.smtp_username, self.smtp_password)
                server.send_message(msg)
            
            return {
                "status": "success",
                "message": f"{'HTML ' if is_html else ''}Email sent successfully via SMTP"
            }
        except Exception as e:
            return {
                "status": "error",
                "message": f"SMTP error: {str(e)}"
            }

