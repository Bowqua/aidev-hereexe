import unittest
from decimal import Decimal

from app.finance.budget import calculate_budget, validate_budget


class ValidateBudgetTests(unittest.TestCase):
    def test_accepts_exact_kopecks_and_missing_budget(self):
        for budget_kop in (None, 0, 1, 1_000_000_001, 9_007_199_254_740_993):
            with self.subTest(budget_kop=budget_kop):
                value = validate_budget(budget_kop)
                self.assertEqual(value, budget_kop)
                self.assertIs(type(value), type(budget_kop))

    def test_rejects_negative_budget(self):
        with self.assertRaises(ValueError):
            validate_budget(-1)

    def test_rejects_non_integer_values_without_coercion(self):
        for value in (True, False, 1.0, 1.5, Decimal("1"), "1"):
            with self.subTest(value=value):
                with self.assertRaises(TypeError):
                    validate_budget(value)


class BudgetValidationIntegrationTests(unittest.TestCase):
    def test_calculates_with_the_validated_budget(self):
        cases = (
            (None, None, None),
            (0, -1, 1),
            (9_007_199_254_740_993, 9_007_199_254_740_992, 0),
        )
        for budget_kop, remaining_kop, over_kop in cases:
            with self.subTest(budget_kop=budget_kop):
                summary = calculate_budget(validate_budget(budget_kop), [1])
                self.assertEqual(summary.spent_kop, 1)
                self.assertEqual(summary.remaining_kop, remaining_kop)
                self.assertEqual(summary.over_kop, over_kop)
