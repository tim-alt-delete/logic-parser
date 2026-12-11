#!/usr/bin/env python3
"""Semantic evaluation and inference for classical propositional logic.

Two complementary ways to judge an argument (premises therefore conclusion)
are provided:

  - Semantic (truth-table) checking: `is_valid_argument` / `find_counterexample`
    decide validity completely, by brute-force over every variable assignment.
    This is always correct, but doesn't explain *why* an argument is valid.

  - Rule-based proof search: `prove` tries to derive the conclusion from the
    premises using classic rules of inference (Modus Ponens, Modus Tollens,
    Hypothetical/Disjunctive Syllogism, Simplification, Conjunction, Addition,
    Double Negation, De Morgan's, Biconditional Elimination), plus
    goal-directed Conditional Proof and Indirect Proof (reductio ad
    absurdum). This covers the common CP/IP patterns from standard
    propositional logic exercises and produces a human-readable
    step-by-step proof, but it is still not guaranteed complete in general
    (it has no proof-by-cases rule, for example). Treat `is_valid_argument`
    as the ground truth (a simple brute-force check) and `prove` as the
    human-readable explanation -- a None result means no proof was found,
    not that the argument is invalid.

Soundness is not decidable from a formula alone: it also requires the actual
truth values of the atomic propositions involved, which the caller supplies
as an `assignment`. An argument is sound here if it is valid AND every
premise evaluates to True under that assignment.
"""

import itertools
from dataclasses import dataclass

from .parser import And, Expr, Iff, Implies, Not, Or, Var


# --- Evaluation --------------------------------------------------------------

def evaluate(expr, assignment):
  """Evaluate an AST node to True/False given a dict of variable name -> bool."""
  if isinstance(expr, Var):
    if expr.name not in assignment:
      raise ValueError(f'No truth value given for variable {expr.name!r}')
    return assignment[expr.name]
  if isinstance(expr, Not):
    return not evaluate(expr.operand, assignment)
  if isinstance(expr, And):
    return evaluate(expr.left, assignment) and evaluate(expr.right, assignment)
  if isinstance(expr, Or):
    return evaluate(expr.left, assignment) or evaluate(expr.right, assignment)
  if isinstance(expr, Implies):
    return (not evaluate(expr.left, assignment)) or evaluate(expr.right, assignment)
  if isinstance(expr, Iff):
    return evaluate(expr.left, assignment) == evaluate(expr.right, assignment)
  raise TypeError(f'Unknown expression node: {expr!r}')


def collect_variables(*exprs):
  """Return the sorted, deduplicated variable names appearing in one or more exprs."""
  names = set()

  def visit(expr):
    if isinstance(expr, Var):
      names.add(expr.name)
    elif isinstance(expr, Not):
      visit(expr.operand)
    elif isinstance(expr, (And, Or, Implies, Iff)):
      visit(expr.left)
      visit(expr.right)
    else:
      raise TypeError(f'Unknown expression node: {expr!r}')

  for expr in exprs:
    visit(expr)
  return sorted(names)


def all_assignments(variable_names):
  """Yield every possible True/False assignment dict for the given variable names."""
  for bits in itertools.product([False, True], repeat=len(variable_names)):
    yield dict(zip(variable_names, bits))


def truth_table(expr):
  """Return (variable_names, rows) where rows is [(assignment, result), ...]."""
  names = collect_variables(expr)
  rows = [(assignment, evaluate(expr, assignment)) for assignment in all_assignments(names)]
  return names, rows


def print_truth_table(expr):
  names, rows = truth_table(expr)
  header = names + [str(expr)]
  print(' | '.join(header))
  for assignment, result in rows:
    cells = [('T' if assignment[name] else 'F') for name in names]
    cells.append('T' if result else 'F')
    print(' | '.join(cells))


# --- Formula-level properties --------------------------------------------------

def is_tautology(expr):
  """A formula is valid (a tautology) if it is True under every assignment."""
  names = collect_variables(expr)
  return all(evaluate(expr, a) for a in all_assignments(names))


def is_contradiction(expr):
  names = collect_variables(expr)
  return all(not evaluate(expr, a) for a in all_assignments(names))


def is_satisfiable(expr):
  return not is_contradiction(expr)


# --- Argument-level properties: validity and soundness -------------------------

def find_counterexample(premises, conclusion):
  """Find an assignment making every premise True and the conclusion False.

  Returns the assignment dict if one exists, else None (meaning the argument
  is valid).
  """
  names = collect_variables(conclusion, *premises)
  for assignment in all_assignments(names):
    if all(evaluate(p, assignment) for p in premises) and not evaluate(conclusion, assignment):
      return assignment
  return None


def is_valid_argument(premises, conclusion):
  """An argument is valid if it's impossible for all premises to be True and
  the conclusion False, i.e. premises semantically entail the conclusion."""
  return find_counterexample(premises, conclusion) is None


def is_sound_argument(premises, conclusion, assignment):
  """An argument is sound if it is valid AND every premise is actually True
  under the given assignment (the real-world truth values of its variables)."""
  names = collect_variables(conclusion, *premises)
  missing = [name for name in names if name not in assignment]
  if missing:
    raise ValueError(f'Missing truth values for: {", ".join(missing)}')
  premises_true = all(evaluate(p, assignment) for p in premises)
  return premises_true and is_valid_argument(premises, conclusion)


# --- Rule-based proof search ---------------------------------------------------

@dataclass(frozen=True)
class ProofStep:
  rule: str
  premises: tuple
  conclusion: Expr
  # Nested steps for Conditional Proof / Indirect Proof: the derivation that
  # happens under the temporary assumption, shown for explanatory purposes.
  subproof: tuple = ()

  def __str__(self):
    if self.rule == 'Conditional Proof':
      assumption = self.premises[0]
      return (f'{self.conclusion}   '
              f'[Conditional Proof: assume {assumption}, derive {self.conclusion.right}]')
    if self.rule == 'Indirect Proof':
      assumption = self.premises[0]
      return f'{self.conclusion}   [Indirect Proof: assume {assumption}, derive a contradiction]'
    used = ', '.join(str(p) for p in self.premises)
    return f'{self.conclusion}   [{self.rule}: {used}]'


def format_proof(steps, indent=0):
  """Render a list of ProofSteps as readable lines, indenting any nested
  Conditional Proof / Indirect Proof subproofs underneath their step."""
  lines = []
  pad = '  ' * indent
  for i, step in enumerate(steps, 1):
    lines.append(f'{pad}{i}. {step}')
    if step.subproof:
      lines.extend(format_proof(list(step.subproof), indent + 1))
  return lines


def _subformulas(expr):
  yield expr
  if isinstance(expr, Not):
    yield from _subformulas(expr.operand)
  elif isinstance(expr, (And, Or, Implies, Iff)):
    yield from _subformulas(expr.left)
    yield from _subformulas(expr.right)


def _build_pool(premises, conclusion):
  """All subformulas (and their negations) of the premises/conclusion.

  Used to keep the unrestricted rules (Conjunction, Addition) from blowing up
  the search space: they're only allowed to produce formulas relevant to
  this particular argument.
  """
  pool = set()
  for expr in list(premises) + [conclusion]:
    pool.update(_subformulas(expr))
  pool.update({Not(e) for e in pool})
  pool.update({e.operand for e in pool if isinstance(e, Not)})
  return pool


def _modus_ponens(facts, pool):
  for f in facts:
    if isinstance(f, Implies) and f.left in facts:
      yield ProofStep('Modus Ponens', (f, f.left), f.right)


def _modus_tollens(facts, pool):
  for f in facts:
    if isinstance(f, Implies) and Not(f.right) in facts:
      yield ProofStep('Modus Tollens', (f, Not(f.right)), Not(f.left))


def _hypothetical_syllogism(facts, pool):
  implications = [f for f in facts if isinstance(f, Implies)]
  for f1 in implications:
    for f2 in implications:
      if f1 is not f2 and f1.right == f2.left:
        yield ProofStep('Hypothetical Syllogism', (f1, f2), Implies(f1.left, f2.right))


def _disjunctive_syllogism(facts, pool):
  for f in facts:
    if isinstance(f, Or):
      if Not(f.left) in facts:
        yield ProofStep('Disjunctive Syllogism', (f, Not(f.left)), f.right)
      if Not(f.right) in facts:
        yield ProofStep('Disjunctive Syllogism', (f, Not(f.right)), f.left)


def _simplification(facts, pool):
  for f in facts:
    if isinstance(f, And):
      yield ProofStep('Simplification', (f,), f.left)
      yield ProofStep('Simplification', (f,), f.right)


def _conjunction(facts, pool):
  fact_list = list(facts)
  for f1 in fact_list:
    for f2 in fact_list:
      if f1 is f2:
        continue
      candidate = And(f1, f2)
      if candidate in pool:
        yield ProofStep('Conjunction', (f1, f2), candidate)


def _addition(facts, pool):
  for f in facts:
    for q in pool:
      candidate = Or(f, q)
      if candidate in pool:
        yield ProofStep('Addition', (f,), candidate)


def _double_negation(facts, pool):
  for f in facts:
    if isinstance(f, Not) and isinstance(f.operand, Not):
      yield ProofStep('Double Negation', (f,), f.operand.operand)
    else:
      yield ProofStep('Double Negation', (f,), Not(Not(f)))


def _de_morgan(facts, pool):
  for f in facts:
    if isinstance(f, Not) and isinstance(f.operand, And):
      a, b = f.operand.left, f.operand.right
      yield ProofStep("De Morgan's", (f,), Or(Not(a), Not(b)))
    elif isinstance(f, Not) and isinstance(f.operand, Or):
      a, b = f.operand.left, f.operand.right
      yield ProofStep("De Morgan's", (f,), And(Not(a), Not(b)))
    elif isinstance(f, Or) and isinstance(f.left, Not) and isinstance(f.right, Not):
      yield ProofStep("De Morgan's", (f,), Not(And(f.left.operand, f.right.operand)))
    elif isinstance(f, And) and isinstance(f.left, Not) and isinstance(f.right, Not):
      yield ProofStep("De Morgan's", (f,), Not(Or(f.left.operand, f.right.operand)))


def _biconditional_elimination(facts, pool):
  for f in facts:
    if isinstance(f, Iff):
      yield ProofStep('Biconditional Elimination', (f,), Implies(f.left, f.right))
      yield ProofStep('Biconditional Elimination', (f,), Implies(f.right, f.left))
      if f.left in facts:
        yield ProofStep('Biconditional Elimination', (f, f.left), f.right)
      if f.right in facts:
        yield ProofStep('Biconditional Elimination', (f, f.right), f.left)


_RULES = [
  _modus_ponens,
  _modus_tollens,
  _hypothetical_syllogism,
  _disjunctive_syllogism,
  _simplification,
  _conjunction,
  _addition,
  _double_negation,
  _de_morgan,
  _biconditional_elimination,
]


def _reconstruct_proof(derivations, conclusion):
  """Walk back from the conclusion through the recorded derivations, producing
  an ordered (premises-first) list of ProofSteps."""
  ordered = []
  visited = set()

  def visit(expr):
    if expr in visited:
      return
    visited.add(expr)
    step = derivations.get(expr)
    if step is None:
      return  # a premise/assumption: nothing to record
    for used in step.premises:
      visit(used)
    ordered.append(step)

  visit(conclusion)
  return ordered


def _find_contradiction(derivations):
  """Return (f, !f) if some fact and its negation are both derived, else None."""
  facts = set(derivations)
  for f in facts:
    if Not(f) in facts:
      return (f, Not(f))
  return None


def _flat_closure(derivations, pool, budget):
  """Apply the flat (assumption-free) rules to a fixpoint, mutating and
  returning `derivations`. `budget` is a one-element list used as a shared,
  mutable step counter so nested recursive calls share the same cap."""
  while budget[0] > 0:
    facts = frozenset(derivations)
    new_steps = []
    seen_conclusions = set()
    for rule in _RULES:
      for step in rule(facts, pool):
        if step.conclusion not in derivations and step.conclusion not in seen_conclusions:
          new_steps.append(step)
          seen_conclusions.add(step.conclusion)
    if not new_steps:
      return derivations
    for step in new_steps:
      if budget[0] <= 0:
        return derivations
      derivations[step.conclusion] = step
      budget[0] -= 1
  return derivations


def _prove_goal(derivations, pool, goal, depth, budget, in_progress):
  """Goal-directed search for `goal`, extending `derivations` in place.

  Tries the flat rules first; if that's not enough and `goal` is an
  implication, applies Conditional Proof (assume the antecedent, recurse on
  the consequent); otherwise applies Indirect Proof (assume the negation of
  `goal`, recurse looking for any contradiction). Returns the (now
  goal-containing) `derivations` dict on success, else None.
  """
  _flat_closure(derivations, pool, budget)
  if goal in derivations:
    return derivations
  if depth <= 0 or budget[0] <= 0:
    return None

  key = (frozenset(derivations), goal)
  if key in in_progress:
    return None
  in_progress = in_progress | {key}

  if isinstance(goal, Implies):
    sub = dict(derivations)
    sub.setdefault(goal.left, None)
    sub = _prove_goal(sub, pool, goal.right, depth - 1, budget, in_progress)
    if sub is None:
      return None
    subproof = _reconstruct_proof(sub, goal.right)
    derivations[goal] = ProofStep('Conditional Proof', (goal.left,), goal, subproof=tuple(subproof))
    return derivations

  negation = goal.operand if isinstance(goal, Not) else Not(goal)
  sub = dict(derivations)
  sub.setdefault(negation, None)
  sub = _expand_with_conditionals(sub, pool, depth - 1, budget, in_progress)
  contradiction = _find_contradiction(sub)
  if contradiction is None:
    return None
  f, not_f = contradiction
  steps = _reconstruct_proof(sub, f)
  for step in _reconstruct_proof(sub, not_f):
    if step not in steps:
      steps.append(step)
  derivations[goal] = ProofStep('Indirect Proof', (negation,), goal, subproof=tuple(steps))
  return derivations


def _expand_with_conditionals(derivations, pool, depth, budget, in_progress):
  """Flat-rule fixpoint, plus (bounded, goal-directed) Conditional Proof for
  any implications in `pool` that are still missing -- repeated until no
  further progress. Only implications are tried as speculative lemmas here:
  Conditional Proof only applies to them, and trying Indirect Proof on every
  other pool member (every bare variable, conjunction, etc.) would waste the
  search budget on goals nothing actually depends on.
  """
  while True:
    _flat_closure(derivations, pool, budget)
    if depth <= 0 or budget[0] <= 0:
      return derivations
    facts = frozenset(derivations)
    progressed = False
    for candidate in pool:
      if not isinstance(candidate, Implies) or candidate in derivations:
        continue
      key = (facts, candidate)
      if key in in_progress:
        continue
      result = _prove_goal(dict(derivations), pool, candidate, depth - 1, budget, in_progress | {key})
      if result is not None:
        derivations[candidate] = result[candidate]
        progressed = True
        break  # re-run the flat closure with the new lemma before trying more
    if not progressed:
      return derivations


def prove(premises, conclusion, max_depth=4, max_steps=2000):
  """Search for a step-by-step proof of conclusion from premises.

  Combines classic rules of inference (Modus Ponens, Modus Tollens, etc.)
  with goal-directed Conditional Proof and Indirect Proof (reductio ad
  absurdum). Both are applied only to the actual goal being sought at each
  step (never speculatively to unrelated formulas), which keeps the search
  fast and its result independent of set/dict iteration order. This handles
  the common Conditional-Proof and Indirect-Proof patterns from standard
  propositional logic exercises, bounded by `max_depth` (nesting of
  hypothetical sub-proofs) and `max_steps` (total derived facts across the
  whole search) as safety caps against runaway search on large formulas.

  Returns a list of ProofSteps (possibly empty, if the conclusion is itself
  one of the premises) on success, or None if no proof was found within the
  given bounds. A None result does NOT mean the argument is invalid --
  check `is_valid_argument` for a decisive answer.
  """
  premises = list(premises)
  if conclusion in premises:
    return []

  pool = _build_pool(premises, conclusion)
  budget = [max_steps]
  derivations = _prove_goal({p: None for p in premises}, pool, conclusion, max_depth, budget, frozenset())
  if derivations is None:
    return None
  return _reconstruct_proof(derivations, conclusion)


# --- Putting it together --------------------------------------------------

@dataclass
class ArgumentReport:
  premises: list
  conclusion: Expr
  valid: bool
  counterexample: dict
  proof: list
  sound: bool  # None if no assignment was supplied

  def __str__(self):
    lines = [
      f'Premises: {"; ".join(str(p) for p in self.premises)}',
      f'Conclusion: {self.conclusion}',
      f'Valid: {self.valid}',
    ]
    if not self.valid:
      lines.append(f'Counterexample: {self.counterexample}')
    elif self.proof is not None:
      lines.append('Proof:')
      lines.extend(f'  {line}' for line in format_proof(self.proof))
    else:
      lines.append('Proof: none found by the available inference rules '
                    '(the argument is still valid, per the truth table)')
    if self.sound is not None:
      lines.append(f'Sound: {self.sound}')
    return '\n'.join(lines)


def analyze_argument(premises, conclusion, assignment=None):
  """Decide validity (truth-table), attempt a rule-based proof, and -- if an
  assignment is supplied -- decide soundness too."""
  counterexample = find_counterexample(premises, conclusion)
  valid = counterexample is None
  proof = prove(premises, conclusion) if valid else None
  sound = is_sound_argument(premises, conclusion, assignment) if assignment is not None else None
  return ArgumentReport(
    premises=list(premises),
    conclusion=conclusion,
    valid=valid,
    counterexample=counterexample,
    proof=proof,
    sound=sound,
  )


if __name__ == '__main__':
  from .parser import parse

  def p(s):
    return parse(s)

  print('--- Modus ponens (valid, provable) ---')
  print(analyze_argument([p('p -> q'), p('p')], p('q'), assignment={'p': True, 'q': True}))

  print('\n--- Chained syllogism (valid, provable) ---')
  print(analyze_argument([p('p -> q'), p('q -> r'), p('p')], p('r')))

  print('\n--- Affirming the consequent (invalid) ---')
  print(analyze_argument([p('p -> q'), p('q')], p('p')))

  print('\n--- Unsound: valid argument, but premise "p" is actually false ---')
  print(analyze_argument([p('p -> q'), p('p')], p('q'), assignment={'p': False, 'q': True}))

  print('\n--- Exportation (valid, needs Conditional Proof) ---')
  print(analyze_argument([p('p -> (q -> r)')], p('(p & q) -> r')))

  print('\n--- Reductio ad absurdum (valid, needs Indirect Proof) ---')
  print(analyze_argument([p('!p -> q'), p('!p -> !q')], p('p')))
