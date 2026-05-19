from __future__ import annotations


class PipelineError(Exception):
    """Base class for expected, user-facing pipeline errors."""


class InputValidationError(PipelineError, ValueError):
    """Raised when user-provided files or parameters are invalid."""
