"""Verified shared catalogue and isolated personal persistence."""

from .catalogue import MemoryCatalogue, PostgresCatalogue

__all__ = ["MemoryCatalogue", "PostgresCatalogue"]
