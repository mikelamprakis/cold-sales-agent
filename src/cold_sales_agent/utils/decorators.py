"""Decorator functions for agents and utilities."""

from typing import Callable, Any


def input_guardrail(func: Callable[..., Any]) -> Callable[..., Any]:
    """Decorator for input guardrails.

    Marks a function as an input guardrail for agent validation.
    The function should accept (ctx, agent, message) and return GuardrailFunctionOutput.
    
    Args:
        func: Function to decorate as a guardrail
        
    Returns:
        Decorated function with guardrail metadata
        
    Example:
        @input_guardrail
        def check_content_safety(ctx, agent, message):
            # Guardrail logic here
            return GuardrailFunctionOutput(...)
    """
    # Mark function as a guardrail
    func.is_guardrail = True
    func.guardrail_type = "input"
    return func