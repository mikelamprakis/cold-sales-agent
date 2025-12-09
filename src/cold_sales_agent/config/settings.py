import os
from dataclasses import dataclass
from typing import Optional

from dotenv import load_dotenv

from cold_sales_agent.utils.utils import get_or_else_raise

@dataclass
class Settings:
    """Application settings loaded from environment variables."""
    # Required Configuration
    openai_api_key: str
    from_email: str
    to_email: str

    # Optional Configuration with defaults
    model: str = "gpt-4o-mini"
    email_provider: str = "smtp"
    
    # LLM API Configuration
    max_tokens: int = 1500
    temperature: float = 0.7
    top_p: float = 1.0
    frequency_penalty: float = 0.0
    presence_penalty: float = 0.0
    max_tool_iterations: int = 10  # Maximum iterations for agent-of-agents pattern
    
    # Multiple AI Model Support
    google_api_key: Optional[str] = None
    deepseek_api_key: Optional[str] = None
    groq_api_key: Optional[str] = None
    
    # SMTP Configuration (for Gmail, etc.)
    smtp_server: str = "smtp.gmail.com"
    smtp_port: int = 587
    smtp_username: str = ""
    smtp_password: str = ""
    
    # Optional SSL Configuration
    ssl_cert_file: Optional[str] = None


def load_settings() -> Settings:
    """Load settings from environment variables."""
    load_dotenv(override=True)
    
    # Required settings
    openai_api_key = get_or_else_raise("OPENAI_API_KEY", "OPENAI_API_KEY environment variable is required")
    email_provider = "smtp"
    from_email = get_or_else_raise("FROM_EMAIL", "FROM_EMAIL environment variable is required")
    to_email = get_or_else_raise("TO_EMAIL", "TO_EMAIL environment variable is required")
    smtp_password = get_or_else_raise("SMTP_PASSWORD", "SMTP_PASSWORD not set. Gmail requires an app password.")
   
    # Optional settings
    model = os.getenv("MODEL", "gpt-4o-mini")
    ssl_cert_file = os.getenv("SSL_CERT_FILE")
    
    # LLM API configuration (with defaults)
    max_tokens = int(os.getenv("MAX_TOKENS", "1500"))
    temperature = float(os.getenv("TEMPERATURE", "0.7"))
    top_p = float(os.getenv("TOP_P", "1.0"))
    frequency_penalty = float(os.getenv("FREQUENCY_PENALTY", "0.0"))
    presence_penalty = float(os.getenv("PRESENCE_PENALTY", "0.0"))
    max_tool_iterations = int(os.getenv("MAX_TOOL_ITERATIONS", "10"))
    
    # Optional AI model API keys
    google_api_key = os.getenv("GOOGLE_API_KEY")
    deepseek_api_key = os.getenv("DEEPSEEK_API_KEY")
    groq_api_key = os.getenv("GROQ_API_KEY")
    
    return Settings(
        openai_api_key=openai_api_key,
        model=model,
        email_provider=email_provider,
        google_api_key=google_api_key,
        deepseek_api_key=deepseek_api_key,
        groq_api_key=groq_api_key,
        smtp_server=os.getenv("SMTP_SERVER", "smtp.gmail.com"),
        smtp_port=int(os.getenv("SMTP_PORT", "587")),
        smtp_username=os.getenv("SMTP_USERNAME", from_email),
        smtp_password=smtp_password or "",
        from_email=from_email,
        to_email=to_email,
        ssl_cert_file=ssl_cert_file,
        max_tokens=max_tokens,
        temperature=temperature,
        top_p=top_p,
        frequency_penalty=frequency_penalty,
        presence_penalty=presence_penalty,
        max_tool_iterations=max_tool_iterations
    )
    

