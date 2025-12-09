"""Utility classes for model management."""


class OpenAIChatCompletionsModel:
    """Model wrapper for OpenAI chat completions.
    
    This class wraps an OpenAI model name and client for use with
    the ModelManager when working with non-standard OpenAI-compatible APIs.
    
    Attributes:
        model: Model name (e.g., "gpt-4o-mini", "deepseek-chat")
        client: OpenAI client instance configured for the model
    """
    
    def __init__(self, model: str, openai_client=None):
        """Initialize the model wrapper.
        
        Args:
            model: Model name (e.g., "gpt-4o-mini")
            openai_client: OpenAI client to use (optional)
        """
        self.model = model
        self.client = openai_client

