from collections.abc import Iterable
from dataclasses import dataclass


def validate_budget(budget_kop: int | None) -> int | None:
    raise NotImplementedError


@dataclass(frozen=True)
class BudgetSummary:
    spent_kop: int
    remaining_kop: int | None
    over_kop: int | None


def calculate_budget(
    budget_kop: int | None, expense_amounts_kop: Iterable[int]
) -> BudgetSummary:
    spent_kop = sum(expense_amounts_kop)
    if budget_kop is None:
        return BudgetSummary(spent_kop, None, None)

    remaining_kop = budget_kop - spent_kop
    return BudgetSummary(spent_kop, remaining_kop, max(0, -remaining_kop))
