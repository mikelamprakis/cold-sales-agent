"""Model manager for handling multiple AI model providers."""

from typing import Dict, Optional, Union

from openai import AsyncOpenAI

from cold_sales_agent.agents.base.llm_client import LLMClient
from cold_sales_agent.config.settings import Settings
from cold_sales_agent.config.model_utils import OpenAIChatCompletionsModel

# Model provider base URLs
GEMINI_BASE_URL = "https://generativelanguage.googleapis.com/v1beta/openai/"
DEEPSEEK_BASE_URL = "https://api.deepseek.com/v1"
GROQ_BASE_URL = "https://api.groq.com/openai/v1"


class ModelManager:
    """Model manager for handling multiple AI model providers."""
    
    settings: Settings
    _clients: Dict[str, AsyncOpenAI]
    _models: Dict[str, Union[str, OpenAIChatCompletionsModel]]
    
    def __init__(self, settings: Settings) -> None:
        """Initialize the model manager with settings."""
        self.settings = settings
        self._clients: Dict[str, AsyncOpenAI] = {}
        self._models: Dict[str, Union[str, OpenAIChatCompletionsModel]] = {}
        self._initialize_models()
    
    def _initialize_models(self) -> None:
        """Initialize available models based on API keys in settings."""
        # Always available: OpenAI models
        self._models["gpt-4o-mini"] = "gpt-4o-mini"
        self._models["gpt-4o"] = "gpt-4o"
        
        # DeepSeek models
        if self.settings.deepseek_api_key:
            deepseek_client = AsyncOpenAI(
                base_url=DEEPSEEK_BASE_URL,
                api_key=self.settings.deepseek_api_key
            )
            self._clients["deepseek"] = deepseek_client
            self._models["deepseek-chat"] = OpenAIChatCompletionsModel(
                model="deepseek-chat",
                openai_client=deepseek_client
            )
        
        # Gemini models
        if self.settings.google_api_key:
            gemini_client = AsyncOpenAI(
                base_url=GEMINI_BASE_URL,
                api_key=self.settings.google_api_key
            )
            self._clients["gemini"] = gemini_client
            self._models["gemini-2.0-flash"] = OpenAIChatCompletionsModel(
                model="gemini-2.0-flash",
                openai_client=gemini_client
            )
        
        # Llama models via Groq
        if self.settings.groq_api_key:
            groq_client = AsyncOpenAI(
                base_url=GROQ_BASE_URL,
                api_key=self.settings.groq_api_key
            )
            self._clients["groq"] = groq_client
            self._models["llama-3.3-70b-versatile"] = OpenAIChatCompletionsModel(
                model="llama-3.3-70b-versatile",
                openai_client=groq_client
            )
    
    def get_model(self, model_name: str) -> Union[str, OpenAIChatCompletionsModel]:
        if model_name not in self._models:
            available = ", ".join(self._models.keys())
            raise ValueError(
                f"Model '{model_name}' is not available. "
                f"Available models: {available}. "
                f"Make sure you have the required API keys in your .env file."
            )
        return self._models[model_name]
    
    def get_available_models(self) -> list[str]:
        """Get a list of all available model names."""
        return list(self._models.keys())
    
    def has_model(self, model_name: str) -> bool:
        """Check if a model is available."""
        return model_name in self._models
    
    def get_llm_client(self, model_name: Optional[str] = None) -> LLMClient:
        """
        Get an LLMClient instance configured for the specified model.
        
        Args:
            model_name: Name of the model to use. If None, uses the default model from settings.
            
        Returns:
            LLMClient instance configured for the specified model
            
        Raises:
            ValueError: If the model is not available
        """
        # Use default model from settings if not specified
        if model_name is None:
            model_name = self.settings.model
        
        # Validate model is available
        if not self.has_model(model_name):
            available = ", ".join(self.get_available_models())
            raise ValueError(
                f"Model '{model_name}' is not available. "
                f"Available models: {available}. "
                f"Make sure you have the required API keys in your .env file."
            )
        
        # Determine which provider this model belongs to
        if model_name in ["gpt-4o-mini", "gpt-4o"]:
            # OpenAI models - use standard OpenAI client
            return LLMClient(
                api_key=self.settings.openai_api_key,
                default_model=model_name,
                settings=self.settings
            )
        elif model_name == "deepseek-chat":
            # DeepSeek model - use pre-configured client
            if "deepseek" not in self._clients:
                raise ValueError("DeepSeek client not initialized. Check DEEPSEEK_API_KEY.")
            return LLMClient(
                api_key=self.settings.deepseek_api_key,
                default_model=model_name,
                client=self._clients["deepseek"],
                settings=self.settings
            )
        elif model_name == "gemini-2.0-flash":
            # Gemini model - use pre-configured client
            if "gemini" not in self._clients:
                raise ValueError("Gemini client not initialized. Check GOOGLE_API_KEY.")
            return LLMClient(
                api_key=self.settings.google_api_key,
                default_model=model_name,
                client=self._clients["gemini"],
                settings=self.settings
            )
        elif model_name == "llama-3.3-70b-versatile":
            # Groq/Llama model - use pre-configured client
            if "groq" not in self._clients:
                raise ValueError("Groq client not initialized. Check GROQ_API_KEY.")
            return LLMClient(
                api_key=self.settings.groq_api_key,
                default_model=model_name,
                client=self._clients["groq"],
                settings=self.settings
            )
        else:
            # Fallback to OpenAI
            return LLMClient(
                api_key=self.settings.openai_api_key,
                default_model=model_name,
                settings=self.settings
            )

