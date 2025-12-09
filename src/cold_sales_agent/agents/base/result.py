"""Result class for agent execution with metadata."""

from typing import Any, List


class Result:
    """Result object from agent execution with metadata."""
    
    final_output: Any
    model: str
    tokens_used: int
    is_structured: bool
    tool_calls_made: int
    tools_used: List[str]

    def __init__(
        self, 
        output: Any, 
        model: str = "", 
        tokens_used: int = 0, 
        is_structured: bool = False
    ) -> None:
        """
        Initialize a Result object.
        
        Args:
            output: The final output from the agent
            model: The model used for execution
            tokens_used: Number of tokens consumed
            is_structured: Whether the output is a structured Pydantic model
        """
        self.final_output = output
        self.model = model
        self.tokens_used = tokens_used
        self.is_structured = is_structured
        self.tool_calls_made = 0  # For agent-of-agents pattern
        self.tools_used: List[str] = []  # List of tool names used

