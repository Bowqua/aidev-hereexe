import unittest

from app.finance.budget import calculate_budget


LONDON_EXPENSES = (4_500_000, 800_000, 1_200_000)


class CalculateBudgetTests(unittest.TestCase):
    def assert_summary(self, summary, expected):
        actual = (summary.spent_kop, summary.remaining_kop, summary.over_kop)
        self.assertEqual(actual, expected)
        self.assertEqual(tuple(map(type, actual)), tuple(map(type, expected)))

    def test_london_within_budget(self):
        summary = calculate_budget(10_000_000, LONDON_EXPENSES)
        self.assert_summary(summary, (6_500_000, 3_500_000, 0))

    def test_additional_expense_exceeds_budget(self):
        summary = calculate_budget(10_000_000, (*LONDON_EXPENSES, 4_000_000))
        self.assert_summary(summary, (10_500_000, -500_000, 500_000))

    def test_missing_budget_has_no_balance_or_overrun(self):
        summary = calculate_budget(None, LONDON_EXPENSES)
        self.assert_summary(summary, (6_500_000, None, None))

    def test_zero_budget_counts_as_set(self):
        summary = calculate_budget(0, LONDON_EXPENSES)
        self.assert_summary(summary, (6_500_000, -6_500_000, 6_500_000))

    def test_expenses_equal_budget(self):
        summary = calculate_budget(101, (100, 1))
        self.assert_summary(summary, (101, 0, 0))

    def test_empty_expenses_leave_full_budget(self):
        summary = calculate_budget(101, ())
        self.assert_summary(summary, (0, 101, 0))

    def test_one_kopeck_stays_exact_with_large_budget(self):
        summary = calculate_budget(9_007_199_254_740_994, iter((1,)))
        self.assert_summary(summary, (1, 9_007_199_254_740_993, 0))
