"""desmos_art package utilities.

This package contains utilities to convert SVG paths to Desmos
expressions. The package exports a small utility used for quick
sanity checks.
"""

__all__ = ["hello"]


def hello() -> str:
    """Return a short greeting for quick checks.

    This function is intentionally tiny and kept for backwards
    compatibility with any callers that import it for smoke tests.
    """
    return "Hello from desmos-art!"
