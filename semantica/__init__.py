"""Semantica — verify what you mean.

Proof-carrying semantic verification for natural language.

Public SDK: ``from semantica import SemanticProject`` or
``from semantica.api import SemanticProject, VerificationResult``.
The SDK wraps the trusted kernel and certificate code; internal
modules (kernel, grounding, parser, sir) remain importable but are
not the stable public surface.
"""
from .api import (
    DIMENSIONS,
    SDK_PROTOCOL_VERSION,
    DimensionResult,
    SemanticProject,
    VerificationResult,
)

__version__ = "0.1.0"

__all__ = [
    "__version__",
    "SDK_PROTOCOL_VERSION",
    "DIMENSIONS",
    "DimensionResult",
    "SemanticProject",
    "VerificationResult",
]
