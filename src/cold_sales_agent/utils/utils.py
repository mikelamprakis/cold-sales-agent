"""Utility functions for agents."""

import os
from contextlib import contextmanager
from cold_sales_agent.utils.logger import log

@contextmanager
def trace(name: str):
    """Context manager for tracing agent execution.
    
    Args:
        name: Name of the trace
        
    Yields:
        Trace context
    """
    log(f"🔍 {name}", verbose_only=True)
    try:
        yield name
    finally:
        pass  # Trace completion logged implicitly


def getOrElseRaise(env_var: str, error_message: str) -> str:
    value = os.getenv(env_var)
    if not value: raise ValueError(error_message)
    return value or ""



