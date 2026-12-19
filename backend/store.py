"""SQLite storage. Each profile is one JSON document: budget inputs, expenses and saved checks."""

from __future__ import annotations

from dataclasses import asdict
from datetime import date
import json
from pathlib import Path
import sqlite3
from threading import RLock
from contextlib import contextmanager

from antive.budget import Budget, Expense, Goal, Income, Obligation
from antive.profiles import TEMPLATES


def _encode(value):
    if isinstance(value, date):
        return value.isoformat()
    raise TypeError(f"Cannot store {type(value).__name__}")


def _day(text: str | None) -> date | None:
    return None if text is None else date.fromisoformat(text)


def budget_to_dict(budget: Budget) -> dict:
    return json.loads(json.dumps(asdict(budget), default=_encode))


def budget_from_dict(data: dict) -> Budget:
    income = data["income"]
    return Budget(
        today=_day(data["today"]),
        balance=data["balance"],
        flex_limit=data["flex_limit"],
        income=Income(income["name"], income["amount"], _day(income["next_on"]), income["every"], income.get("anchor_day")),
        obligations=[
            Obligation(row["id"], row["name"], row["amount"], _day(row["due"]), row["every"], row["kind"], row.get("anchor_day"))
            for row in data["obligations"]
        ],
        goal=Goal(**data["goal"]) if data.get("goal") else None,
        expenses=[
            Expense(row["id"], _day(row["on"]), row["item"], row["amount"], row["bucket"], row.get("check_id"))
            for row in data["expenses"]
        ],
    )


class Store:
    def __init__(self, path: str | Path):
        if str(path) != ":memory:":
            Path(path).parent.mkdir(parents=True, exist_ok=True)
        self.db = sqlite3.connect(str(path), check_same_thread=False)
        self.db.execute("CREATE TABLE IF NOT EXISTS profiles (id TEXT PRIMARY KEY, document TEXT NOT NULL)")
        self.db.commit()
        self.lock = RLock()
        for template in TEMPLATES:
            if self.get(template) is None:
                self.reset(template, template)

    # One SQLite connection is shared by the request threads, so reads take the lock as writes do.
    def get(self, profile_id: str) -> dict | None:
        with self.lock:
            row = self.db.execute("SELECT document FROM profiles WHERE id = ?", (profile_id,)).fetchone()
        return json.loads(row[0]) if row else None

    def all(self) -> list[dict]:
        with self.lock:
            rows = self.db.execute("SELECT document FROM profiles ORDER BY id").fetchall()
        return [json.loads(row[0]) for row in rows]

    def put(self, profile: dict) -> dict:
        text = json.dumps(profile, default=_encode)
        with self.lock:
            self.db.execute("INSERT OR REPLACE INTO profiles (id, document) VALUES (?, ?)", (profile["id"], text))
            self.db.commit()
        return json.loads(text)

    def reset(self, profile_id: str, template: str, name: str | None = None) -> dict:
        label, factory = TEMPLATES[template]
        return self.put({
            "id": profile_id,
            "name": name or label,
            "template": template,
            "budget": budget_to_dict(factory()),
            "checks": [],
            "next_id": 1,
        })

    def delete(self, profile_id: str) -> None:
        with self.lock:
            self.db.execute("DELETE FROM profiles WHERE id = ?", (profile_id,))
            self.db.commit()

    @contextmanager
    def editing(self, profile_id: str):
        """Read, change and save one profile while holding the write lock."""
        with self.lock:
            profile = self.get(profile_id)
            if profile is None:
                raise KeyError(profile_id)
            yield profile
            self.put(profile)


def new_id(profile: dict, prefix: str) -> str:
    number = profile.get("next_id", 1)
    profile["next_id"] = number + 1
    return f"{prefix}{number}"
