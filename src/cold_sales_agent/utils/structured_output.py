"""Utility functions for handling structured outputs with fallback logic."""

from typing import Any, Callable, Optional, Type, TypeVar

from pydantic import BaseModel

from cold_sales_agent.utils.logger import warn

T = TypeVar('T', bound=BaseModel)


def extract_structured_output(
    result: Any,
    expected_type: Type[T],
    fallback_factory: Optional[Callable[[Any], T]] = None
) -> T:
    """
    Extract structured output from a Result object with fallback handling.
    
    This is a common pattern used throughout the codebase to handle cases where
    the LLM doesn't return properly structured output.
    
    Args:
        result: Result object with final_output attribute
        expected_type: The Pydantic model type expected (e.g., SalesEmail)
        fallback_factory: Optional callable that takes the raw output and returns a fallback instance.
                         If None, will attempt to create a minimal fallback.
    
    Returns:
        Instance of expected_type, either from structured output or fallback
    """
    if not hasattr(result, 'is_structured') or not hasattr(result, 'final_output'):
        # Not a Result object, treat as raw output
        raw_output = result
        warn(f"Non-structured output received, using fallback for {expected_type.__name__}")
        if fallback_factory:
            return fallback_factory(raw_output)
        return _create_minimal_fallback(expected_type, raw_output)
    
    if result.is_structured and isinstance(result.final_output, expected_type):
        return result.final_output
    
    # Fallback case - try to use model's fallback method if available
    warn(f"Non-structured output for {expected_type.__name__}, using fallback")
    raw_output = result.final_output
    
    # Try model's fallback classmethod first
    if hasattr(expected_type, 'fallback') and callable(getattr(expected_type, 'fallback')):
        try:
            return expected_type.fallback(raw_output)
        except Exception:
            pass  # Fall through to factory or minimal fallback
    
    if fallback_factory:
        return fallback_factory(raw_output)
    return _create_minimal_fallback(expected_type, raw_output)


def _create_minimal_fallback(model_type: Type[T], raw_output: Any) -> T:
    """
    Create a minimal fallback instance of a Pydantic model.
    
    This is a last resort when no specific fallback factory is provided.
    Note: This may fail if the model has required fields without defaults.
    """
    # Try to create with minimal data
    try:
        # Get field defaults from the model
        field_defaults = {}
        for field_name, field_info in model_type.model_fields.items():
            if field_info.default is not ...:
                field_defaults[field_name] = field_info.default
            elif field_info.default_factory:
                field_defaults[field_name] = field_info.default_factory()
        
        # Try to use string representation of raw output for text fields
        if 'body' in field_defaults or 'content' in field_defaults:
            if 'body' in field_defaults:
                field_defaults['body'] = str(raw_output)
            if 'content' in field_defaults:
                field_defaults['content'] = str(raw_output)
        
        return model_type(**field_defaults)
    except Exception:
        # If all else fails, try with just the raw output as a string
        # This will only work if the model has very few required fields
        return model_type.model_validate({"content": str(raw_output)})


def extract_structured_outputs(
    results: list[Any],
    expected_type: Type[T],
    fallback_factory: Optional[Callable[[Any], T]] = None
) -> list[T]:
    """
    Extract structured outputs from a list of Result objects.
    
    Args:
        results: List of Result objects
        expected_type: The Pydantic model type expected
        fallback_factory: Optional fallback factory function
    
    Returns:
        List of extracted structured outputs (with fallbacks where needed)
    """
    return [
        extract_structured_output(result, expected_type, fallback_factory)
        for result in results
    ]

