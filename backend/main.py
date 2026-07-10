"""Vercel entrypoint — exposes the FastAPI app at backend root."""

from app.main import app

__all__ = ["app"]
