"""Entry point: uvicorn backend.main:app --reload"""

from .app import create_app, protect_local_ledger

app = protect_local_ledger(create_app())
