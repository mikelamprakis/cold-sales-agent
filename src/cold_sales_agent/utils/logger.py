"""Concise logging utility for the cold sales agent."""

import sys
from typing import Optional

# Global verbose flag
_verbose: bool = True

def set_verbose(enabled: bool):
    """Set global verbose logging mode."""
    global _verbose
    _verbose = enabled


def is_verbose() -> bool:
    """Check if verbose logging is enabled."""
    return _verbose


def log(message: str, verbose_only: bool = False):
    """Log a message if verbose mode is enabled or if verbose_only is False."""
    if not verbose_only or _verbose:
        print(message, file=sys.stdout)


def error(message: str):
    """Log an error message (always shown)."""
    print(f"❌ {message}", file=sys.stderr)


def warn(message: str):
    """Log a warning message (always shown)."""
    print(f"⚠️  {message}", file=sys.stderr)


def info(message: str, verbose_only: bool = True):
    """Log an info message (respects verbose flag)."""
    if not verbose_only or _verbose:
        print(f"ℹ️  {message}", file=sys.stdout)


def success(message: str, verbose_only: bool = True):
    """Log a success message (respects verbose flag)."""
    if not verbose_only or _verbose:
        print(f"✅ {message}", file=sys.stdout)

