"""Entry point: uvicorn backend.main:app --reload"""

from .app import create_app

app = create_app()
