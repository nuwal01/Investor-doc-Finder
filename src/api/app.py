"""Stable ASGI entrypoint: uvicorn src.api.app:app."""
from src.api.main import app, create_app

__all__ = ["app", "create_app"]
