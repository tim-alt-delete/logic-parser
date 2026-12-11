from logic_parser.inference import evaluate, is_satisfiable
from logic_parser.normal_forms import (
  cnf_clauses,
  dnf_terms,
  dpll_sat,
  is_satisfiable_sat,
  to_cnf,
  to_dnf,
  to_nnf,
)
from logic_parser.parser import And, Not, Or, parse

from helpers import assert_equivalent

FORMULAS = [
  'p -> (q -> r)',
  '(p <-> q) & !p',
  'p & !p',
  'p | !p',
  '(p & q) | (!p & r)',
  '(p -> q) & (q -> r) & p & !r',
  'p <-> (q | r)',
  '!(p & q) | (r <-> s)',
]


def test_nnf_only_negates_variables():
  def check_nnf(expr):
    if isinstance(expr, Not):
      assert not isinstance(expr.operand, (And, Or, Not))
    if isinstance(expr, (And, Or)):
      check_nnf(expr.left)
      check_nnf(expr.right)

  for formula in FORMULAS:
    check_nnf(to_nnf(parse(formula)))


def test_nnf_is_logically_equivalent():
  for formula in FORMULAS:
    expr = parse(formula)
    assert_equivalent(expr, to_nnf(expr))


def test_cnf_is_logically_equivalent():
  for formula in FORMULAS:
    expr = parse(formula)
    assert_equivalent(expr, to_cnf(expr))


def test_dnf_is_logically_equivalent():
  for formula in FORMULAS:
    expr = parse(formula)
    assert_equivalent(expr, to_dnf(expr))


def test_cnf_clauses_shape():
  clauses = cnf_clauses(parse('p | !q'))
  assert clauses == [frozenset({('p', True), ('q', False)})]


def test_dnf_terms_shape():
  terms = dnf_terms(parse('p & !q'))
  assert terms == [frozenset({('p', True), ('q', False)})]


def test_dpll_sat_finds_satisfying_assignment():
  expr = parse('(p & q) | (!p & r)')
  assignment = dpll_sat(expr)
  assert assignment is not None
  assert evaluate(expr, assignment) is True


def test_dpll_sat_detects_unsatisfiable():
  assert dpll_sat(parse('p & !p')) is None


def test_sat_agrees_with_truth_table_for_all_formulas():
  for formula in FORMULAS:
    expr = parse(formula)
    assert is_satisfiable_sat(expr) == is_satisfiable(expr)
