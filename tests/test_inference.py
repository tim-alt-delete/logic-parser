from logic_parser.inference import (
  ArgumentReport,
  analyze_argument,
  evaluate,
  find_counterexample,
  format_proof,
  is_contradiction,
  is_satisfiable,
  is_sound_argument,
  is_tautology,
  is_valid_argument,
  prove,
)
from logic_parser.parser import parse

import pytest


# --- evaluate ---------------------------------------------------------------

def test_evaluate_all_connectives():
  assignment = {'p': True, 'q': False}
  assert evaluate(parse('p & q'), assignment) is False
  assert evaluate(parse('p | q'), assignment) is True
  assert evaluate(parse('!p'), assignment) is False
  assert evaluate(parse('p -> q'), assignment) is False
  assert evaluate(parse('q -> p'), assignment) is True
  assert evaluate(parse('p <-> q'), assignment) is False


def test_evaluate_missing_variable_raises():
  with pytest.raises(ValueError):
    evaluate(parse('p & q'), {'p': True})


# --- formula-level properties ------------------------------------------------

def test_is_tautology():
  assert is_tautology(parse('p | !p')) is True
  assert is_tautology(parse('p & q')) is False


def test_is_contradiction():
  assert is_contradiction(parse('p & !p')) is True
  assert is_contradiction(parse('p | !p')) is False


def test_is_satisfiable():
  assert is_satisfiable(parse('p & q')) is True
  assert is_satisfiable(parse('p & !p')) is False


# --- argument validity and soundness -----------------------------------------

def test_modus_ponens_is_valid():
  premises = [parse('p -> q'), parse('p')]
  conclusion = parse('q')
  assert find_counterexample(premises, conclusion) is None
  assert is_valid_argument(premises, conclusion) is True


def test_affirming_the_consequent_is_invalid():
  premises = [parse('p -> q'), parse('q')]
  conclusion = parse('p')
  counterexample = find_counterexample(premises, conclusion)
  assert counterexample == {'p': False, 'q': True}
  assert is_valid_argument(premises, conclusion) is False


def test_sound_argument_requires_valid_and_true_premises():
  premises = [parse('p -> q'), parse('p')]
  conclusion = parse('q')
  assert is_sound_argument(premises, conclusion, {'p': True, 'q': True}) is True
  # Same valid argument form, but premise "p" is actually false: unsound.
  assert is_sound_argument(premises, conclusion, {'p': False, 'q': True}) is False


def test_sound_argument_raises_on_missing_variable():
  premises = [parse('p -> q')]
  conclusion = parse('q')
  with pytest.raises(ValueError):
    is_sound_argument(premises, conclusion, {'p': True})


# --- rule-based proof search --------------------------------------------------

def test_prove_modus_ponens():
  proof = prove([parse('p -> q'), parse('p')], parse('q'))
  assert proof is not None
  assert proof[-1].conclusion == parse('q')
  assert proof[-1].rule == 'Modus Ponens'


def test_prove_chained_syllogism():
  proof = prove([parse('p -> q'), parse('q -> r'), parse('p')], parse('r'))
  assert proof is not None
  assert proof[-1].conclusion == parse('r')


def test_prove_returns_none_for_invalid_argument():
  # Affirming the consequent: no sequence of sound inference rules can
  # derive 'p' from these premises, because the argument isn't valid.
  proof = prove([parse('p -> q'), parse('q')], parse('p'))
  assert proof is None


def test_prove_conditional_proof_exportation():
  # (p & q) -> r needs Conditional Proof: it isn't reachable by the flat
  # rules alone from a single premise p -> (q -> r).
  proof = prove([parse('p -> (q -> r)')], parse('(p & q) -> r'))
  assert proof is not None
  assert proof[-1].rule == 'Conditional Proof'
  assert proof[-1].conclusion == parse('(p & q) -> r')


def test_prove_indirect_proof_reductio():
  proof = prove([parse('!p -> q'), parse('!p -> !q')], parse('p'))
  assert proof is not None
  assert proof[-1].rule == 'Indirect Proof'
  assert proof[-1].conclusion == parse('p')


def test_prove_is_order_independent_regression():
  # Regression test for a bug where Conditional Proof's goal-directed search
  # relied on speculative Indirect Proof over every pool member, making the
  # result depend on arbitrary set-iteration order. Run several times to
  # catch any reintroduced nondeterminism.
  for _ in range(20):
    proof = prove([parse('p -> (q -> r)')], parse('(p & q) -> r'))
    assert proof is not None


# --- putting it together -----------------------------------------------------

def test_analyze_argument_valid_and_sound():
  report = analyze_argument(
    [parse('p -> q'), parse('p')], parse('q'), assignment={'p': True, 'q': True}
  )
  assert isinstance(report, ArgumentReport)
  assert report.valid is True
  assert report.sound is True
  assert report.proof is not None


def test_analyze_argument_invalid_reports_counterexample():
  report = analyze_argument([parse('p -> q'), parse('q')], parse('p'))
  assert report.valid is False
  assert report.counterexample == {'p': False, 'q': True}
  assert report.sound is None  # no assignment supplied


def test_analyze_argument_str_does_not_crash():
  report = analyze_argument([parse('p -> q'), parse('p')], parse('q'))
  text = str(report)
  assert 'Valid: True' in text
  assert 'Modus Ponens' in text


def test_format_proof_indents_nested_subproof():
  proof = prove([parse('p -> (q -> r)')], parse('(p & q) -> r'))
  lines = format_proof(proof)
  assert lines[0].startswith('1. ')
  assert any(line.startswith('  ') for line in lines)  # nested subproof step
