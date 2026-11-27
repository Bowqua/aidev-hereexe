from collections.abc import Iterable
from dataclasses import dataclass


def validate_budget(budget_kop: int | None) -> int | None:
    if budget_kop is None:
        return None
    if type(budget_kop) is not int:
        raise TypeError("budget_kop must be an integer number of kopecks or None")
    if budget_kop < 0:
        raise ValueError("budget_kop must be non-negative")
    return budget_kop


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
