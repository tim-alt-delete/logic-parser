#!/usr/bin/env python3
"""Normal-form conversion and a DPLL SAT solver for propositional logic.

  - `to_nnf` pushes negations down to the variables (Negation Normal Form),
    eliminating -> and <-> along the way.
  - `to_cnf` / `to_dnf` distribute Or over And (or And over Or) on top of the
    NNF to produce Conjunctive / Disjunctive Normal Form, both as an AST
    (`Expr`) and as a flat clause/term list of (name, polarity) literals --
    the representation `dpll_sat` operates on directly.
  - `dpll_sat` is a classic DPLL (Davis-Putnam-Logemann-Loveland) solver with
    unit propagation and pure-literal elimination: often much faster than
    brute-force truth tables for formulas with many variables, since it
    prunes large parts of the search space instead of checking every
    assignment.

A literal is a (variable_name, is_positive) tuple; a clause/term is a
frozenset of literals.
"""

from .parser import And, Expr, Iff, Implies, Not, Or, Var

from .inference import collect_variables


# --- Negation Normal Form -------------------------------------------------

def to_nnf(expr):
  """Rewrite expr, eliminating -> / <->, so that every Not is applied
  directly to a variable."""
  if isinstance(expr, Var):
    return expr
  if isinstance(expr, Not):
    return _negate(expr.operand)
  if isinstance(expr, And):
    return And(to_nnf(expr.left), to_nnf(expr.right))
  if isinstance(expr, Or):
    return Or(to_nnf(expr.left), to_nnf(expr.right))
  if isinstance(expr, Implies):
    return Or(_negate(expr.left), to_nnf(expr.right))
  if isinstance(expr, Iff):
    return Or(
      And(to_nnf(expr.left), to_nnf(expr.right)),
      And(_negate(expr.left), _negate(expr.right)),
    )
  raise TypeError(f'Unknown expression node: {expr!r}')


def _negate(expr):
  """NNF of Not(expr): push the negation one level down and recurse."""
  if isinstance(expr, Var):
    return Not(expr)
  if isinstance(expr, Not):
    return to_nnf(expr.operand)  # double negation elimination
  if isinstance(expr, And):
    return Or(_negate(expr.left), _negate(expr.right))  # De Morgan's
  if isinstance(expr, Or):
    return And(_negate(expr.left), _negate(expr.right))  # De Morgan's
  if isinstance(expr, Implies):
    return And(to_nnf(expr.left), _negate(expr.right))
  if isinstance(expr, Iff):
    return Or(
      And(to_nnf(expr.left), _negate(expr.right)),
      And(_negate(expr.left), to_nnf(expr.right)),
    )
  raise TypeError(f'Unknown expression node: {expr!r}')


# --- Clause/term <-> literal helpers --------------------------------------

def _literal(expr):
  """expr must already be a literal (Var or Not(Var)); return (name, polarity)."""
  if isinstance(expr, Var):
    return (expr.name, True)
  if isinstance(expr, Not) and isinstance(expr.operand, Var):
    return (expr.operand.name, False)
  raise TypeError(f'Expected a literal, got {expr!r}')


def _literal_to_expr(literal):
  name, positive = literal
  return Var(name) if positive else Not(Var(name))


def _groups_to_expr(groups, inner_op, outer_op):
  """Rebuild an Expr from a list of frozensets of literals: each group becomes
  `inner_op` of its literals, and the groups are combined with `outer_op`."""
  group_exprs = []
  for group in groups:
    literals = [_literal_to_expr(lit) for lit in group]
    group_expr = literals[0]
    for lit in literals[1:]:
      group_expr = inner_op(group_expr, lit)
    group_exprs.append(group_expr)
  expr = group_exprs[0]
  for group_expr in group_exprs[1:]:
    expr = outer_op(expr, group_expr)
  return expr


# --- CNF -------------------------------------------------------------------

def _cnf_clauses(nnf_expr):
  """expr must be in NNF. Returns a list of clauses (frozensets of literals)
  whose conjunction is equivalent to expr."""
  if isinstance(nnf_expr, (Var, Not)):
    return [frozenset({_literal(nnf_expr)})]
  if isinstance(nnf_expr, And):
    return _cnf_clauses(nnf_expr.left) + _cnf_clauses(nnf_expr.right)
  if isinstance(nnf_expr, Or):
    left = _cnf_clauses(nnf_expr.left)
    right = _cnf_clauses(nnf_expr.right)
    return [l | r for l in left for r in right]
  raise TypeError(f'Expected an NNF expression, got {nnf_expr!r}')


def cnf_clauses(expr):
  """Convert expr to CNF, returned as a list of clauses (frozensets of
  (name, polarity) literals), suitable for a SAT solver."""
  return _cnf_clauses(to_nnf(expr))


def to_cnf(expr):
  """Convert expr to Conjunctive Normal Form, as an Expr (And-of-Ors)."""
  return _groups_to_expr(cnf_clauses(expr), Or, And)


# --- DNF -------------------------------------------------------------------

def _dnf_terms(nnf_expr):
  """expr must be in NNF. Returns a list of terms (frozensets of literals)
  whose disjunction is equivalent to expr."""
  if isinstance(nnf_expr, (Var, Not)):
    return [frozenset({_literal(nnf_expr)})]
  if isinstance(nnf_expr, Or):
    return _dnf_terms(nnf_expr.left) + _dnf_terms(nnf_expr.right)
  if isinstance(nnf_expr, And):
    left = _dnf_terms(nnf_expr.left)
    right = _dnf_terms(nnf_expr.right)
    return [l | r for l in left for r in right]
  raise TypeError(f'Expected an NNF expression, got {nnf_expr!r}')


def dnf_terms(expr):
  """Convert expr to DNF, returned as a list of terms (frozensets of
  (name, polarity) literals)."""
  return _dnf_terms(to_nnf(expr))


def to_dnf(expr):
  """Convert expr to Disjunctive Normal Form, as an Expr (Or-of-Ands)."""
  return _groups_to_expr(dnf_terms(expr), And, Or)


# --- DPLL SAT solver ---------------------------------------------------------

def _simplify(clauses, assignment):
  """Remove satisfied clauses and falsified literals given `assignment`.
  Returns (new_clauses, conflict) -- conflict is True if some clause became
  empty (unsatisfiable under this assignment)."""
  new_clauses = []
  for clause in clauses:
    satisfied = False
    remaining = set()
    for name, positive in clause:
      value = assignment.get(name)
      if value is None:
        remaining.add((name, positive))
      elif value == positive:
        satisfied = True
        break
    if satisfied:
      continue
    if not remaining:
      return None, True
    new_clauses.append(frozenset(remaining))
  return new_clauses, False


def _find_unit(clauses):
  for clause in clauses:
    if len(clause) == 1:
      return next(iter(clause))
  return None


def _find_pure_literal(clauses):
  polarities = {}
  for clause in clauses:
    for name, positive in clause:
      polarities.setdefault(name, set()).add(positive)
  for name, polarity_set in polarities.items():
    if len(polarity_set) == 1:
      return name, next(iter(polarity_set))
  return None


def _dpll(clauses, assignment):
  while True:
    clauses, conflict = _simplify(clauses, assignment)
    if conflict:
      return None
    if not clauses:
      return assignment
    unit = _find_unit(clauses)
    if unit is not None:
      name, positive = unit
      assignment = {**assignment, name: positive}
      continue
    pure = _find_pure_literal(clauses)
    if pure is not None:
      name, positive = pure
      assignment = {**assignment, name: positive}
      continue
    break

  name = next(iter(clauses[0]))[0]
  for positive in (True, False):
    result = _dpll(clauses, {**assignment, name: positive})
    if result is not None:
      return result
  return None


def dpll_sat(expr):
  """Find a satisfying assignment for expr using DPLL, or None if expr is
  unsatisfiable. Variables that don't affect satisfiability are included in
  the result (arbitrarily set to True)."""
  assignment = _dpll(cnf_clauses(expr), {})
  if assignment is None:
    return None
  for name in collect_variables(expr):
    assignment.setdefault(name, True)
  return assignment


def is_satisfiable_sat(expr):
  return dpll_sat(expr) is not None


if __name__ == '__main__':
  from .parser import parse

  for formula in ['p -> (q -> r)', '(p <-> q) & !p', 'p & !p', 'p | !p']:
    expr = parse(formula)
    print(f'{formula}')
    print(f'  NNF: {to_nnf(expr)}')
    print(f'  CNF: {to_cnf(expr)}')
    print(f'  DNF: {to_dnf(expr)}')
    print(f'  SAT: {dpll_sat(expr)}')
    print()
