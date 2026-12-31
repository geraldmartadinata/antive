"""Antive HTTP API.

Run from the repository root:

    uvicorn backend.main:app --reload

Budget numbers come from antive.budget (deterministic). The intent classifier and
parser draft the purchase from Indonesian text, and the user confirms it. Guidance
comes from antive.rag, which falls back to the cited template.
"""

from __future__ import annotations

from datetime import date, timedelta
import os
import re
from typing import Literal
from urllib.parse import urlsplit
from uuid import UUID

from fastapi import FastAPI, HTTPException
from fastapi.concurrency import run_in_threadpool
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field, model_validator
from starlette.middleware.trustedhost import TrustedHostMiddleware

from antive.impulse import ReasonError, check_reason, clean_reflection
from antive.budget import (
    MAX_WAIT_DAYS, WAIT_PROJECTION_MONTHS, Expense, Goal, Income, Installment, Obligation, PaymentMethod,
    add_months, advance, compare, spending_room,
)
from antive.ai.web import PurchaseSignals, analyze as preview, purchase_guidance
from antive.profiles import TEMPLATES
from antive.rag import RagSettings

from .receipts import router as receipt_router
from .store import Store, budget_from_dict, budget_to_dict, new_id

MAX_HORIZON_DAYS = 366
MAX_BODY_BYTES = 64 * 1024  # Every request here is a short form. Photos have their own route and limit.
SAFE_METHODS = {"GET", "HEAD", "OPTIONS"}


# ---------- request bodies ----------

class TextIn(BaseModel):
    text: str = Field(min_length=1, max_length=500)


class DatedTextIn(TextIn):
    today: date = Field(ge=date(2000, 1, 1), le=date(2100, 1, 1))


class InstallmentIn(BaseModel):
    payment: int | None = Field(default=None, ge=1, le=10**12)
    months: int | None = Field(default=None, ge=1, le=60)
    first_due: date | None = None
    upfront: int | None = Field(default=None, ge=0, le=10**12)


class PurchaseIn(BaseModel):
    item: str = Field(min_length=1, max_length=100)
    price: int | None = Field(default=None, ge=0, le=10**12)
    bucket: Literal["flexible", "essential"] = "flexible"
    urgent: bool = False
    pressure: bool = False
    payment_method: PaymentMethod | None = None
    cash_buffer: int = Field(default=0, ge=0, le=10**12)
    installment: InstallmentIn | None = None
    text: str | None = Field(default=None, max_length=500)

    @model_validator(mode="after")
    def payment_terms(self):
        terms = self.installment
        if terms is None:
            return self
        if self.payment_method == "cash":
            raise ValueError("Pembayaran tunai tidak memiliki angsuran.")
        if self.payment_method == "paylater" and terms.months is not None and terms.months > 12:
            raise ValueError("Tenor PayLater di Antive adalah 1 sampai 12 bulan.")
        if self.payment_method == "credit" and (terms.months not in (None, 1) or terms.upfront not in (None, 0)):
            raise ValueError("Masukkan satu jumlah tagihan kartu kredit yang akan dilunasi.")
        if self.payment_method == "installment" and terms.months == 1:
            raise ValueError("Cicilan terdiri dari 2 sampai 60 pembayaran bulanan.")
        return self


class CheckIn(PurchaseIn):
    request_id: UUID | None = None


class ReflectionIn(BaseModel):
    mood: Literal["calm", "happy", "bored", "stressed", "tired", "rushed"] | None = None
    band: Literal["light", "reflect", "pause"] | None = Field(default=None, description="Impulse signal band from the Cek reflection")
    planned: int | None = Field(default=None, ge=0, le=5, description="Agreement with 'I planned this purchase'")


class ReasonIn(BaseModel):
    code: str = Field(min_length=1, max_length=40)
    note: str = Field(default="", max_length=200)


class DecisionIn(BaseModel):
    action: Literal["buy_cash", "buy_installment", "wait", "skip"]
    days: int = Field(default=1, ge=1, le=MAX_WAIT_DAYS, description="Days until the purchase is reviewed again")
    until: date | None = None
    reflection: ReflectionIn | None = None
    reason: ReasonIn | None = Field(default=None, description="Required to buy before a pause has ended")


class ExpenseIn(BaseModel):
    item: str = Field(min_length=1, max_length=100)
    amount: int = Field(ge=1, le=10**12)
    bucket: Literal["flexible", "essential"] = "flexible"
    on: date | None = None
    request_id: UUID | None = None


class IncomeIn(BaseModel):
    name: str = Field(min_length=1, max_length=60)
    amount: int = Field(ge=0, le=10**12)
    next_on: date
    every: Literal["monthly", "weekly"]


class ObligationIn(BaseModel):
    id: str | None = Field(default=None, max_length=40)
    name: str = Field(min_length=1, max_length=60)
    amount: int = Field(ge=1, le=10**12)
    due: date
    every: Literal["monthly", "weekly", "once"] = "once"
    kind: Literal["bill", "saving"] = "bill"


class GoalIn(BaseModel):
    name: str = Field(min_length=1, max_length=60)
    saved: int = Field(ge=0, le=10**12)
    target: int = Field(ge=1, le=10**12)


class SettingsIn(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=60)
    balance: int | None = Field(default=None, ge=-10**12, le=10**12)
    flex_limit: int | None = Field(default=None, ge=0, le=10**12)
    income: IncomeIn | None = None
    obligations: list[ObligationIn] | None = Field(default=None, max_length=50)
    goal: GoalIn | None = None


class NewProfileIn(BaseModel):
    template: Literal["pekerja", "mahasiswa"]
    name: str | None = Field(default=None, min_length=1, max_length=60)
    id: str | None = Field(default=None, pattern=r"^[a-z0-9-]{1,40}$")


class AdvanceIn(BaseModel):
    to: date


class SignalsIn(BaseModel):
    urgent: bool = False
    pressure: bool = False
    has_installment: bool = False
    missing_installment: bool = False
    purchase_gap: bool = False
    bill_gap: bool = False
    goal_gap: bool = False

    @model_validator(mode="after")
    def consistent(self):
        if self.missing_installment and not self.has_installment:
            raise ValueError("missing_installment needs has_installment")
        return self


# ---------- helpers ----------

def to_installment(data: dict | None) -> Installment | None:
    if data is None:
        return None
    due = data.get("first_due")
    return Installment(
        payment=data.get("payment"), months=data.get("months"),
        first_due=date.fromisoformat(due) if isinstance(due, str) else due,
        upfront=data.get("upfront"),
    )


def evaluate(budget, purchase: dict) -> dict:
    return compare(
        budget, purchase.get("price"), to_installment(purchase.get("installment")),
        method=purchase.get("payment_method"), buffer=purchase.get("cash_buffer", 0),
    )


def require_near_first_due(body: "PurchaseIn", today: date) -> None:
    """The projection walks every payday up to the last payment, so a far-off date would hold the server."""
    first_due = body.installment.first_due if body.installment else None
    if first_due is not None and (first_due - today).days > MAX_HORIZON_DAYS:
        raise HTTPException(422, "Tanggal cicilan pertama paling jauh satu tahun dari hari ini.")


def signals_for(purchase: dict, comparison: dict) -> PurchaseSignals:
    options = {option["kind"]: option for option in comparison["options"]}
    cash = options["cash_now"]
    plan = options.get("installment")
    return PurchaseSignals(
        urgent=bool(purchase.get("urgent")),
        pressure=bool(purchase.get("pressure")),
        has_installment=plan is not None,
        missing_installment=plan is not None and plan["status"] == "incomplete",
        purchase_gap=bool(cash.get("purchase_gap")),
        bill_gap=bool(cash.get("bill_gap")),
        goal_gap=bool(cash.get("goal_gap")),
    )


def check_view(budget, check: dict) -> dict:
    comparison = evaluate(budget, check)
    return {**check, "comparison": comparison, "signals": signals_for(check, comparison).__dict__}


def profile_view(profile: dict) -> dict:
    budget = budget_from_dict(profile["budget"])
    return {
        "id": profile["id"], "name": profile["name"], "template": profile["template"],
        "settings": profile["budget"], "budget": spending_room(budget),
    }


def summary(profile: dict) -> dict:
    checks = profile["checks"]
    decided = [check for check in checks if check.get("decision")]
    skipped = [check for check in decided if check["decision"]["action"] == "skip"]
    let_go = [check for check in skipped if check["decision"].get("after_wait")]
    return {
        "checks": len(checks),
        "open": len(checks) - len(decided) + sum(1 for check in decided if check["decision"]["action"] == "wait"),
        "skipped": len(skipped),
        "bought": sum(1 for check in decided if check["decision"]["action"].startswith("buy")),
        "money_kept": sum(check.get("price") or 0 for check in skipped),
        "let_go": len(let_go),
        "bought_after_wait": sum(1 for check in decided
                                 if check["decision"]["action"].startswith("buy") and check["decision"].get("after_wait")),
    }


def find_check(profile: dict, check_id: str) -> dict:
    for check in profile["checks"]:
        if check["id"] == check_id:
            return check
    raise HTTPException(404, "Check not found")


# ---------- application ----------

class BodyLimit:
    """Refuses a large body while it arrives. Otherwise the whole of it is held in memory before any check."""

    def __init__(self, app, limit: int = MAX_BODY_BYTES):
        self.app, self.limit = app, limit

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http" or scope["path"].startswith("/api/ocr/"):
            return await self.app(scope, receive, send)
        length = dict(scope["headers"]).get(b"content-length", b"0")
        if length.isdigit() and int(length) > self.limit:
            return await JSONResponse({"detail": "Permintaan terlalu besar."}, status_code=413)(scope, receive, send)
        seen = 0

        async def counted():
            nonlocal seen
            message = await receive()
            seen += len(message.get("body", b""))
            if seen > self.limit:
                raise HTTPException(413, "Permintaan terlalu besar.")
            return message

        return await self.app(scope, counted, send)


def cors_origins() -> list[str]:
    return [origin.strip() for origin in os.getenv(
        "ANTIVE_CORS_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173").split(",") if origin.strip()]


def protect_local_ledger(app: FastAPI) -> FastAPI:
    """For the servers that can write to the ledger. It has no login, so only this computer's own pages may use it."""
    trusted = set(cors_origins())

    @app.middleware("http")
    async def own_pages_only(request, call_next):
        if request.method not in SAFE_METHODS:
            origin, site = request.headers.get("origin"), request.headers.get("sec-fetch-site")
            if origin is None:
                allowed = site in {None, "same-origin", "none"}
            else:
                allowed = origin in trusted or urlsplit(origin).netloc == request.headers.get("host")
            if not allowed:
                return JSONResponse({"detail": "Permintaan dari situs lain ditolak."}, status_code=403)
        return await call_next(request)

    app.add_middleware(TrustedHostMiddleware, allowed_hosts=["localhost", "127.0.0.1", "testserver"])
    return app

def create_app(db_path: str | None = None, rag_settings: RagSettings | None | Literal["env"] = "env") -> FastAPI:
    store = Store(db_path or os.getenv("ANTIVE_DB", "data/antive.sqlite3"))
    settings = RagSettings.from_environment() if rag_settings == "env" else rag_settings

    app = FastAPI(title="Antive API", version="1.0.0",
                  description="Pre-purchase budget checks with cited reflection prompts.")
    app.add_middleware(
        CORSMiddleware,
        allow_origins=cors_origins(),
        allow_methods=["*"], allow_headers=["*"],
    )
    app.state.store = store
    app.include_router(receipt_router)

    @app.middleware("http")
    async def browser_protections(request, call_next):
        """No other site may frame Antive, and pasted markup cannot redirect its links or forms."""
        response = await call_next(request)
        response.headers.setdefault("Content-Security-Policy",
                                    "frame-ancestors 'none'; base-uri 'self'; form-action 'self'; object-src 'none'")
        response.headers.setdefault("X-Frame-Options", "DENY")
        response.headers.setdefault("X-Content-Type-Options", "nosniff")
        response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
        return response

    app.add_middleware(BodyLimit)

    def load(profile_id: str) -> dict:
        profile = store.get(profile_id)
        if profile is None:
            raise HTTPException(404, "Profile not found")
        return profile

    def editing(profile_id: str):
        load(profile_id)
        return store.editing(profile_id)

    @app.get("/health")
    def health():
        return {"ok": True, "generation": "configured" if settings else "template_only",
                "profile_mode": getattr(app.state, "profile_mode", "writable")}

    # Profiles
    @app.get("/profiles")
    def list_profiles():
        return [profile_view(profile) for profile in store.all()]

    @app.post("/profiles", status_code=201)
    def create_profile(body: NewProfileIn):
        profile_id = body.id or f"{body.template}-{len(store.all()) + 1}"
        if store.get(profile_id):
            raise HTTPException(409, "Profile already exists")
        return profile_view(store.reset(profile_id, body.template, body.name))

    @app.get("/profiles/{profile_id}")
    def get_profile(profile_id: str):
        profile = load(profile_id)
        return {**profile_view(profile), "summary": summary(profile)}

    @app.delete("/profiles/{profile_id}", status_code=204)
    def delete_profile(profile_id: str):
        load(profile_id)
        store.delete(profile_id)

    @app.post("/profiles/{profile_id}/reset")
    def reset_profile(profile_id: str):
        profile = load(profile_id)
        return profile_view(store.reset(profile_id, profile["template"], profile["name"]))

    @app.patch("/profiles/{profile_id}")
    def update_settings(profile_id: str, body: SettingsIn):
        with editing(profile_id) as profile:
            budget = budget_from_dict(profile["budget"])
            if body.name is not None:
                profile["name"] = body.name
            if body.balance is not None:
                budget.balance = body.balance
            if body.flex_limit is not None:
                budget.flex_limit = body.flex_limit
            if body.income is not None:
                if body.income.next_on <= budget.today:
                    raise HTTPException(422, "The next income date must be after today")
                if (body.income.next_on - budget.today).days > MAX_HORIZON_DAYS:
                    raise HTTPException(422, "The next income date must be within one year")
                budget.income = Income(body.income.name, body.income.amount, body.income.next_on, body.income.every)
            if body.obligations is not None:
                if any(row.due <= budget.today for row in body.obligations):
                    raise HTTPException(422, "Bills and deposits must be due after today")
                ids = [row.id or re.sub(r"[^a-z0-9]+", "-", row.name.casefold()).strip("-") or "tagihan"
                       for row in body.obligations]
                ids = [f"{value}-{index}" if ids.count(value) > 1 else value for index, value in enumerate(ids)]
                previous_obligations = {row.id: row for row in budget.obligations}
                revised = []
                for obligation_id, row in zip(ids, body.obligations):
                    previous = previous_obligations.get(obligation_id)
                    anchor = previous.anchor_day if previous and (previous.due, previous.every) == (row.due, row.every) else None
                    revised.append(Obligation(obligation_id, row.name, row.amount, row.due, row.every, row.kind, anchor))
                budget.obligations = revised
            if body.goal is not None:
                budget.goal = Goal(body.goal.name, body.goal.saved, body.goal.target)
            profile["budget"] = budget_to_dict(budget)
        return profile_view(store.get(profile_id))

    @app.get("/profiles/{profile_id}/budget")
    def get_budget(profile_id: str):
        return spending_room(budget_from_dict(load(profile_id)["budget"]))

    @app.post("/profiles/{profile_id}/advance")
    def advance_date(profile_id: str, body: AdvanceIn):
        with editing(profile_id) as profile:
            budget = budget_from_dict(profile["budget"])
            if body.to < budget.today:
                raise HTTPException(422, "The date can only move forward")
            if (body.to - budget.today).days > MAX_HORIZON_DAYS:
                raise HTTPException(422, "Move at most one year at a time")
            budget, log = advance(budget, body.to)
            profile["budget"] = budget_to_dict(budget)
        return {"events": log, "budget": spending_room(budget)}

    # Text to draft
    @app.post("/profiles/{profile_id}/parse")
    def parse(profile_id: str, body: TextIn):
        return read_text(body.text, budget_from_dict(load(profile_id)["budget"]).today)

    # The screens keep the budget in the browser, so they send only the text and their date.
    @app.post("/api/parse")
    def parse_text(body: DatedTextIn):
        return read_text(body.text, body.today)

    def read_text(text: str, today: date) -> dict:
        draft = preview(text, today)
        intent = draft["intent"]  # Intent and fields must describe one and the same draft.
        confirm = [name for name in ("item", "price") if not draft[name]]
        if draft["installment"]:
            confirm += [f"installment.{name}" for name, value in draft["installment"].items() if value is None]
        return {"intent": intent, "draft": draft, "needs_confirmation": confirm}

    # Purchase checks
    @app.post("/profiles/{profile_id}/checks/evaluate")
    def evaluate_purchase(profile_id: str, body: PurchaseIn):
        budget = budget_from_dict(load(profile_id)["budget"])
        require_near_first_due(body, budget.today)
        return check_view(budget, body.model_dump(mode="json"))

    @app.post("/profiles/{profile_id}/checks", status_code=201)
    def save_check(profile_id: str, body: CheckIn):
        purchase = body.model_dump(mode="json", exclude={"request_id"})
        with editing(profile_id) as profile:
            budget = budget_from_dict(profile["budget"])
            require_near_first_due(body, budget.today)
            if body.request_id is not None:
                request_id = str(body.request_id)
                for existing in profile["checks"]:
                    if existing.get("request_id") == request_id:
                        if PurchaseIn.model_validate(existing).model_dump(mode="json") != purchase:
                            raise HTTPException(409, "This request ID belongs to another purchase")
                        return check_view(budget, existing)
            check = {"id": new_id(profile, "c"), "created_on": budget.today.isoformat(),
                     **purchase, "decision": None}
            if body.request_id is not None:
                check["request_id"] = request_id
            profile["checks"].append(check)
        return check_view(budget, check)

    @app.get("/profiles/{profile_id}/checks")
    def list_checks(profile_id: str):
        profile = load(profile_id)
        return list(reversed(profile["checks"]))

    @app.get("/profiles/{profile_id}/checks/{check_id}")
    def reopen_check(profile_id: str, check_id: str):
        profile = load(profile_id)
        return check_view(budget_from_dict(profile["budget"]), find_check(profile, check_id))

    @app.delete("/profiles/{profile_id}/checks/{check_id}", status_code=204)
    def delete_check(profile_id: str, check_id: str):
        with editing(profile_id) as profile:
            check = find_check(profile, check_id)
            profile["checks"].remove(check)

    @app.get("/profiles/{profile_id}/checks/{check_id}/guidance")
    async def check_guidance(profile_id: str, check_id: str):
        profile = load(profile_id)
        check = find_check(profile, check_id)
        signals = signals_for(check, evaluate(budget_from_dict(profile["budget"]), check))
        return await run_in_threadpool(purchase_guidance, signals, settings)

    @app.post("/profiles/{profile_id}/checks/{check_id}/decision")
    def decide(profile_id: str, check_id: str, body: DecisionIn):
        with editing(profile_id) as profile:
            budget = budget_from_dict(profile["budget"])
            check = find_check(profile, check_id)
            previous = check.get("decision")
            if previous and previous["action"] != "wait":
                raise HTTPException(409, "This check already has a final decision")
            decision = {"action": body.action, "on": budget.today.isoformat()}
            waited = bool(previous)  # only a wait can precede another decision
            waited_out = waited and previous.get("until", "") <= budget.today.isoformat()
            reflection = clean_reflection(body.reflection.model_dump(exclude_none=True) if body.reflection else None) \
                or (previous or {}).get("reflection")
            if body.action.startswith("buy") and not waited_out:
                reason = body.reason.model_dump() if body.reason else None
                try:
                    check_reason(reason, reflection)
                except ReasonError as error:
                    raise HTTPException(422, str(error)) from None
                decision["reason"] = {"code": reason["code"], "note": " ".join(reason["note"].split())}
            if reflection:
                decision["reflection"] = reflection
            if waited:
                decision["after_wait"] = True

            if body.action == "buy_cash":
                if check.get("price") is None:
                    raise HTTPException(422, "Confirm the price first")
                budget.balance -= check["price"]
                budget.expenses.append(Expense(new_id(profile, "e"), budget.today, check["item"],
                                               check["price"], check["bucket"], check["id"]))
            elif body.action == "buy_installment":
                plan = next((option for option in evaluate(budget, check)["options"]
                             if option["kind"] == "installment"), None)
                if plan is None or plan["status"] != "ready":
                    raise HTTPException(422, "Confirm the payment, months, first due date and upfront cost first")
                upfront = plan["terms"]["upfront"]
                if upfront:
                    budget.balance -= upfront
                    budget.expenses.append(Expense(new_id(profile, "e"), budget.today, f"DP {check['item']}",
                                                   upfront, check["bucket"], check["id"]))
                label = {"paylater": "PayLater", "credit": "Tagihan kartu kredit", "installment": "Cicilan"}[plan["method"]]
                payments = [payment for payment in plan["payments"] if payment["on"] > budget.today]
                for month, payment in enumerate(payments, start=1):
                    suffix = f" {month}/{len(payments)}" if len(payments) > 1 else ""
                    budget.obligations.append(Obligation(
                        f"{check['id']}-{month}", f"{label} {check['item']}{suffix}",
                        payment["amount"], payment["on"], "once", "bill"))
            elif body.action == "wait":
                until = body.until or budget.today + timedelta(days=body.days)
                if not budget.today < until <= add_months(budget.today, WAIT_PROJECTION_MONTHS):
                    raise HTTPException(422, "Pilih tanggal tinjau setelah hari ini dan dalam lima tahun.")
                decision["until"] = until.isoformat()

            check["decision"] = decision
            profile["budget"] = budget_to_dict(budget)
        return {"check": check, "budget": spending_room(budget), "summary": summary(store.get(profile_id))}

    # Expenses
    @app.get("/profiles/{profile_id}/expenses")
    def list_expenses(profile_id: str):
        return list(reversed(load(profile_id)["budget"]["expenses"]))

    @app.post("/profiles/{profile_id}/expenses", status_code=201)
    def log_expense(profile_id: str, body: ExpenseIn):
        with editing(profile_id) as profile:
            budget = budget_from_dict(profile["budget"])
            requests = profile.setdefault("expense_requests", {})
            request_id = str(body.request_id) if body.request_id is not None else None
            existing_id = requests.get(request_id)
            if existing_id is not None:
                saved = next(row for row in budget_to_dict(budget)["expenses"] if row["id"] == existing_id)
                if (saved["item"], saved["amount"], saved["bucket"]) != (body.item, body.amount, body.bucket) or (
                    body.on is not None and saved["on"] != body.on.isoformat()
                ):
                    raise HTTPException(409, "This request ID belongs to another expense")
                return {"expense": saved, "budget": spending_room(budget)}
            on = body.on or budget.today
            if on > budget.today:
                raise HTTPException(422, "Log expenses on or before today")
            expense = Expense(new_id(profile, "e"), on, body.item, body.amount, body.bucket)
            budget.expenses.append(expense)
            if request_id is not None:
                requests[request_id] = expense.id
            budget.balance -= body.amount
            profile["budget"] = budget_to_dict(budget)
        return {"expense": budget_to_dict(budget)["expenses"][-1], "budget": spending_room(budget)}

    @app.get("/profiles/{profile_id}/summary")
    def get_summary(profile_id: str):
        return summary(load(profile_id))

    # Guidance from confirmed signals (for callers that hold their own comparison)
    @app.post("/guidance")
    async def guidance(body: SignalsIn):
        return await run_in_threadpool(purchase_guidance, PurchaseSignals(**body.model_dump()), settings)

    @app.get("/templates")
    def templates():
        return [{"id": key, "name": label} for key, (label, _) in TEMPLATES.items()]

    return app

