"""Error handling utilities for consistent error management."""

import json
from typing import Any, Callable, Optional

from openai import OpenAIError

from cold_sales_agent.utils.logger import error, log


def handle_llm_error(
    agent_name: str,
    exception: Exception,
    context: Optional[dict[str, Any]] = None,
    verbose: bool = False
) -> str:
    """
    Handle LLM-related errors with consistent formatting and context.
    
    Args:
        agent_name: Name of the agent that encountered the error
        exception: The exception that was raised
        context: Optional dictionary with additional context (model, has_tools, etc.)
        verbose: Whether to log verbose details
    
    Returns:
        User-friendly error message
    """
    error_msg = f"Error for {agent_name}"
    
    # Handle specific exception types
    if isinstance(exception, OpenAIError):
        error_msg = f"OpenAI API error for {agent_name}"
        if hasattr(exception, 'status_code'):
            error_msg += f": Status {exception.status_code}"
        if hasattr(exception, 'message'):
            error_msg += f" - {exception.message}"
        else:
            error_msg += f" - {str(exception)}"
    elif isinstance(exception, json.JSONDecodeError):
        error_msg = f"JSON parsing error for {agent_name}: {str(exception)}"
    elif isinstance(exception, ValueError):
        error_msg = f"Validation error for {agent_name}: {str(exception)}"
    else:
        error_msg = f"Unexpected error for {agent_name}: {str(exception)}"
    
    # Log the error
    error(error_msg)
    
    # Log context if verbose
    if verbose and context:
        context_str = ", ".join(f"{k}={v}" for k, v in context.items())
        log(f"Context: {context_str}", verbose_only=True)
    
    return error_msg


def safe_execute(
    func: Callable[[], Any],
    agent_name: str,
    default_return: Any,
    context: Optional[dict[str, Any]] = None,
    verbose: bool = False
) -> Any:
    """
    Safely execute a function with consistent error handling.
    
    Args:
        func: Function to execute (no arguments)
        agent_name: Name of the agent/operation for error reporting
        default_return: Value to return if execution fails
        context: Optional context dictionary for error reporting
        verbose: Whether to log verbose error details
    
    Returns:
        Result of func() or default_return if execution fails
    """
    try:
        return func()
    except Exception as e:
        handle_llm_error(agent_name, e, context, verbose)
        return default_return

