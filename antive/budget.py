"""Deterministic budget engine for Antive.

Every amount is an integer number of rupiah and every date is a calendar date.
Nothing here uses a model: the spending room, affected bills and the savings
goal effect are calculated from the user's confirmed inputs, so the same inputs
always give the same answer.

Conventions
-----------
* A pay period runs from the last income date up to (not including) the next
  income date. The flexible spending limit applies per pay period.
* Events dated on or before ``Budget.today`` have already happened. Pending
  incomes and obligations are always dated after ``today``.
* On the same day, income arrives first, then bills and savings deposits are
  paid, then the purchase is made.
* Spending room = min(flexible limit left this period,
  balance - bills and deposits due before the next income).
"""

from __future__ import annotations

from calendar import monthrange
from dataclasses import dataclass, field, replace
from datetime import date, timedelta
from typing import Iterator, Literal

Every = Literal["monthly", "weekly", "once"]
Kind = Literal["bill", "saving"]
Bucket = Literal["flexible", "essential"]

INCOME, OBLIGATION, SPEND = 0, 1, 2


def add_months(day: date, months: int, anchor_day: int | None = None) -> date:
    anchor = anchor_day or day.day
    index = day.year * 12 + day.month - 1 + months
    year, month = divmod(index, 12)
    month += 1
    return date(year, month, min(anchor, monthrange(year, month)[1]))


def step(day: date, every: Every, count: int = 1, anchor_day: int | None = None) -> date | None:
    if every == "monthly":
        return add_months(day, count, anchor_day)
    if every == "weekly":
        return day + timedelta(weeks=count)
    return None


@dataclass
class Income:
    name: str
    amount: int
    next_on: date
    every: Literal["monthly", "weekly"] = "monthly"
    anchor_day: int | None = None

    def __post_init__(self):
        if self.anchor_day is None and self.every == "monthly":
            self.anchor_day = self.next_on.day

    def dates(self, start: date, end: date) -> Iterator[date]:
        """Income dates d with start <= d < end, beginning at next_on."""
        day = self.next_on
        while day < end:
            if day >= start:
                yield day
            day = step(day, self.every, 1, self.anchor_day)

    def after(self, day: date) -> date:
        """First income date strictly after ``day``."""
        current = self.next_on
        while current <= day:
            current = step(current, self.every, 1, self.anchor_day)
        return current

    def period_days(self) -> int:
        return (step(self.next_on, self.every, 1, self.anchor_day) - self.next_on).days


@dataclass
class Obligation:
    id: str
    name: str
    amount: int
    due: date
    every: Every = "once"
    kind: Kind = "bill"
    anchor_day: int | None = None

    def __post_init__(self):
        if self.anchor_day is None and self.every == "monthly":
            self.anchor_day = self.due.day

    def dates(self, start: date, end: date) -> Iterator[date]:
        day = self.due
        while day is not None and day < end:
            if day >= start:
                yield day
            day = step(day, self.every, 1, self.anchor_day)


@dataclass
class Goal:
    name: str
    saved: int
    target: int


@dataclass
class Expense:
    id: str
    on: date
    item: str
    amount: int
    bucket: Bucket = "flexible"
    check_id: str | None = None


@dataclass
class Budget:
    today: date
    balance: int
    flex_limit: int
    income: Income
    obligations: list[Obligation] = field(default_factory=list)
    goal: Goal | None = None
    expenses: list[Expense] = field(default_factory=list)

    def period_start(self) -> date:
        return step(self.income.next_on, self.income.every, -1, self.income.anchor_day)

    def flex_spent(self) -> int:
        start = self.period_start()
        return sum(
            expense.amount for expense in self.expenses
            if expense.bucket == "flexible" and start <= expense.on <= self.today
        )


@dataclass(frozen=True)
class Installment:
    payment: int | None
    months: int | None
    first_due: date | None
    upfront: int | None

    def missing(self) -> list[str]:
        return [name for name in ("payment", "months", "first_due", "upfront") if getattr(self, name) is None]


def _obligations_between(budget: Budget, start: date, end: date) -> list[dict]:
    """Obligation occurrences with start <= due < end, in date order."""
    rows = [
        {"id": item.id, "name": item.name, "kind": item.kind, "due": due, "amount": item.amount}
        for item in budget.obligations
        for due in item.dates(start, end)
    ]
    return sorted(rows, key=lambda row: (row["due"], row["kind"] != "bill", row["name"]))


def spending_room(budget: Budget) -> dict:
    """The amount that can go to a flexible purchase today without missing a bill or deposit."""
    next_income = budget.income.next_on
    upcoming = _obligations_between(budget, budget.today + timedelta(days=1), next_income)
    reserved = sum(row["amount"] for row in upcoming)
    spent = budget.flex_spent()
    limit_left = max(0, budget.flex_limit - spent)
    free_balance = budget.balance - reserved
    return {
        "today": budget.today,
        "balance": budget.balance,
        "period_start": budget.period_start(),
        "next_income": {"on": next_income, "amount": budget.income.amount, "name": budget.income.name},
        "flex_limit": budget.flex_limit,
        "flex_spent": spent,
        "flex_left": limit_left,
        "due_before_income": upcoming,
        "reserved_for_obligations": reserved,
        "free_balance": free_balance,
        "room": max(0, min(limit_left, free_balance)),
        "limited_by": "flexible_limit" if limit_left <= free_balance else "balance",
        "goal": None if budget.goal is None else {
            "name": budget.goal.name, "saved": budget.goal.saved, "target": budget.goal.target,
        },
    }


def project(budget: Budget, spends: list[tuple[date, int]]) -> dict:
    """Simulate the budget forward with extra flexible spends.

    Runs until the income after the last spend, so every bill and deposit that
    the spends could affect is checked.
    """
    if not spends:
        raise ValueError("At least one payment is required")
    spends = sorted(spends)
    if spends[0][0] < budget.today:
        raise ValueError("Payments cannot be dated before today")
    end = budget.income.after(spends[-1][0])
    start = budget.today + timedelta(days=1)

    events = [(day, INCOME, budget.income.amount, None) for day in budget.income.dates(start, end)]
    events += [(row["due"], OBLIGATION, row["amount"], row) for row in _obligations_between(budget, start, end)]
    events += [(day, SPEND, amount, None) for day, amount in spends]
    events.sort(key=lambda event: (event[0], event[1]))

    balance = budget.balance
    flex_spent = budget.flex_spent()
    next_income = budget.income.next_on
    goal_saved = budget.goal.saved if budget.goal else 0
    payments, bill_gaps, goal_gaps = [], [], []

    for index, (day, kind, amount, row) in enumerate(events):
        if kind == INCOME:
            balance += amount
            flex_spent = 0
            next_income = budget.income.after(day)
        elif kind == OBLIGATION:
            paid = min(amount, max(balance, 0))
            balance -= amount
            if row["kind"] == "saving":
                goal_saved += paid
            if paid < amount:
                gap = {"name": row["name"], "due": day, "amount": amount, "short": amount - paid}
                (goal_gaps if row["kind"] == "saving" else bill_gaps).append(gap)
        else:
            reserved = sum(
                other_amount for other_day, other_kind, other_amount, _ in events[index + 1:]
                if other_kind == OBLIGATION and other_day < next_income
            )
            room = max(0, min(budget.flex_limit - flex_spent, balance - reserved))
            payments.append({
                "on": day, "amount": amount, "room": room, "gap": max(0, amount - room),
                "share_of_period_limit": round(amount / budget.flex_limit, 3) if budget.flex_limit else None,
            })
            balance -= amount
            flex_spent += amount

    purchase_gap = max(payment["gap"] for payment in payments)
    bill_gap = sum(gap["short"] for gap in bill_gaps)
    goal_gap = sum(gap["short"] for gap in goal_gaps)
    return {
        "payments": payments,
        "total": sum(amount for _, amount in spends),
        "room": payments[0]["room"],
        "purchase_gap": purchase_gap,
        "bill_gap": bill_gap,
        "bill_gaps": bill_gaps,
        "goal_gap": goal_gap,
        "goal_gaps": goal_gaps,
        "goal_saved_after": goal_saved if budget.goal else None,
        "checked_until": end - timedelta(days=1),
        "fits": purchase_gap == 0 and bill_gap == 0 and goal_gap == 0,
    }


def compare(budget: Budget, price: int | None, installment: Installment | None = None) -> dict:
    """Compare paying cash today, at the next income date, and in installments."""
    options = []
    for kind, day in (("cash_now", budget.today), ("next_income", budget.income.next_on)):
        if price is None:
            options.append({"kind": kind, "status": "incomplete", "missing": ["price"]})
        else:
            options.append({"kind": kind, "status": "ready", "pay_on": day, **project(budget, [(day, price)])})

    if installment is not None:
        missing = installment.missing()
        if not missing and installment.first_due <= budget.today:
            missing = ["first_due"]
        if missing:
            options.append({"kind": "installment", "status": "incomplete", "missing": missing})
        else:
            schedule = [(budget.today, installment.upfront)] if installment.upfront else []
            schedule += [
                (add_months(installment.first_due, month), installment.payment)
                for month in range(installment.months)
            ]
            result = project(budget, schedule)
            options.append({
                "kind": "installment",
                "status": "ready",
                "pay_on": schedule[0][0],
                "terms": {
                    "payment": installment.payment, "months": installment.months,
                    "first_due": installment.first_due, "upfront": installment.upfront,
                },
                "extra_cost": None if price is None else result["total"] - price,
                **result,
            })

    room = spending_room(budget)
    reference = price if price is not None else None
    return {
        "today": budget.today,
        "room": room["room"],
        "flex_limit": budget.flex_limit,
        "price": price,
        "price_in_income_days": (
            None if reference is None or not budget.income.amount
            else round(reference / (budget.income.amount / budget.income.period_days()), 1)
        ),
        "options": options,
    }


def advance(budget: Budget, to: date) -> tuple[Budget, list[dict]]:
    """Move the simulated date forward, receiving income and paying bills and deposits."""
    if to < budget.today:
        raise ValueError("The date can only move forward")
    start, end = budget.today + timedelta(days=1), to + timedelta(days=1)
    events = [(day, INCOME, budget.income.amount, None) for day in budget.income.dates(start, end)]
    events += [(row["due"], OBLIGATION, row["amount"], row) for row in _obligations_between(budget, start, end)]
    events.sort(key=lambda event: (event[0], event[1]))

    balance = budget.balance
    goal = replace(budget.goal) if budget.goal else None
    log = []
    for day, kind, amount, row in events:
        if kind == INCOME:
            balance += amount
            log.append({"on": day, "type": "income", "name": budget.income.name, "amount": amount})
        else:
            balance -= amount
            if row["kind"] == "saving" and goal:
                goal.saved += amount
            log.append({"on": day, "type": row["kind"], "name": row["name"], "amount": amount,
                        "short": max(0, -balance) if balance < 0 else 0})

    obligations = []
    for item in budget.obligations:
        upcoming = next(iter(item.dates(end, date.max)), None)
        if upcoming is not None:
            obligations.append(replace(item, due=upcoming))
    income = replace(budget.income, next_on=budget.income.after(to))
    return replace(budget, today=to, balance=balance, income=income, obligations=obligations, goal=goal), log
