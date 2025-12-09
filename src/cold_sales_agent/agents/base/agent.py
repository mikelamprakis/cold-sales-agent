"""Base agent class for OpenAI-based agents."""

from typing import Any, Callable, List, Optional, Type

from openai import AsyncOpenAI
from pydantic import BaseModel


class Agent:
    """Base agent class for OpenAI-based agents."""
    
    name: str
    instructions: str
    model: Optional[str]
    output_type: Optional[Type[BaseModel]]
    input_guardrails: List[Callable[..., Any]]
    tools: List[Callable[..., Any]]
    
    def __init__(self, name: str, instructions: str, model: Optional[str] = None, output_type: Optional[Type[BaseModel]] = None, input_guardrails: Optional[List[Callable[..., Any]]] = None, tools: Optional[List[Callable[..., Any]]] = None) -> None:
        """Initialize an agent.
        
        Args:
            name: Name of the agent
            instructions: Instructions for the agent
            model: Model to use (e.g., "gpt-4o-mini")
            output_type: Pydantic model for structured outputs
            input_guardrails: List of guardrail functions for input validation
            tools: List of tool functions (for agent-of-agents pattern)
        """
        self.name = name
        self.instructions = instructions
        self.model = model
        self.output_type = output_type
        self.input_guardrails = input_guardrails or []
        self.tools = tools or []
        
    def as_tool(
        self, 
        tool_name: str, 
        tool_description: str, 
        runner: Optional[Any] = None
    ) -> Callable[[str], Any]:
        """Convert this agent into a tool that other agents can use.
        
        This enables the agent-of-agents pattern where one agent can call other agents as tools.
        
        Args:
            tool_name: Name of the tool
            tool_description: Description of what the tool does
            runner: Optional LLMClient instance to use (if None, will use default)
            
        Returns:
            An async function that calls this agent via LLMClient.run()
        """
        agent_self = self
        tool_runner = runner
        
        async def tool_function(prompt: str) -> str:
            """Tool function that calls the agent via LLMClient."""
            from .LLMClient import LLMClient
            # Use provided runner or create/get default instance
            if tool_runner:
                client_instance = tool_runner
            else:
                # Create a default LLMClient instance if none provided
                client_instance = LLMClient()
            result = await client_instance.run(agent_self, prompt)
            return str(result.final_output) if result.final_output else ""
        
        tool_function.name = tool_name
        tool_function.description = tool_description
        
        return tool_function
