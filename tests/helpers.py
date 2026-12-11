"""Shared test helpers."""

from logic_parser.inference import all_assignments, collect_variables, evaluate


def assert_equivalent(expr_a, expr_b):
  """Assert two formulas agree on every assignment of their combined variables."""
  names = collect_variables(expr_a, expr_b)
  for assignment in all_assignments(names):
    assert evaluate(expr_a, assignment) == evaluate(expr_b, assignment), (
      f'{expr_a} and {expr_b} disagree under {assignment}'
    )
