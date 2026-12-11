# logic-parser

A small, from-scratch toolkit for classical propositional logic in Python: a
lexer, a recursive-descent parser, a semantic/inference engine (validity,
soundness, step-by-step proofs), and normal-form conversion with a DPLL SAT
solver. Includes an interactive shell.

## Install

```bash
git clone https://github.com/tim-alt-delete/logic-parser.git
cd logic-parser
pip install -e .[dev]   # editable install, plus pytest for the test suite
```

Requires Python 3.9+.

## Usage

### Interactive shell

```bash
logic-parser            # after `pip install -e .`
# or, without installing:
python -m logic_parser
```

Two kinds of input:

```
> (p and q) -> r
Token(type=<TokenType.VAR: 8>, value='p', position=1)
...
=> ((p & q) -> r)

> p -> q; p |- q
Premises: (p -> q); p
Conclusion: q
Valid: True
Proof:
  1. q   [Modus Ponens: (p -> q), p]

> p -> q; p |- q ;; p=true, q=true
Premises: (p -> q); p
Conclusion: q
Valid: True
Proof:
  1. q   [Modus Ponens: (p -> q), p]
Sound: True
```

Type `help` inside the shell for the full command summary, `exit` or `quit`
to leave.

### As a library

```python
from logic_parser.parser import parse
from logic_parser.inference import analyze_argument
from logic_parser.normal_forms import to_cnf, dpll_sat

report = analyze_argument(
    [parse('p -> q'), parse('p')], parse('q'), assignment={'p': True, 'q': True}
)
print(report)  # Valid: True, Sound: True, with a Modus Ponens proof

print(to_cnf(parse('p -> (q & r)')))   # ((!p | q) & (!p | r))
print(dpll_sat(parse('(p & q) | r')))  # e.g. {'p': True, 'q': True, 'r': True}
```

## Grammar

| Meaning         | Accepted spellings         |
|-----------------|-----------------------------|
| Variable        | any identifier, e.g. `p`, `q1`, `foo` |
| Negation        | `not`, `!`, `~`, `¬`        |
| Conjunction     | `and`, `&`, `∧`             |
| Disjunction     | `or`, `\|`, `∨`              |
| Implication     | `implies`, `->`, `→`        |
| Biconditional   | `iff`, `<->`, `↔`           |
| Grouping        | `(` `)`                     |

Precedence, lowest to highest: `<->` (left-assoc) < `->` (right-assoc) <
`\|` (left-assoc) < `&` (left-assoc) < `!` (right-assoc, unary) < atoms.

## Modules

- **`logic_parser.lexer`** -- `tokenize(text)` -> list of `Token`s;
  raises `LexError` on an unrecognized character.
- **`logic_parser.parser`** -- `parse(text)` -> an AST of `Var` / `Not` /
  `And` / `Or` / `Implies` / `Iff`; raises `LexError` / `ParseError`.
- **`logic_parser.inference`** -- semantics and argument checking:
  - `evaluate`, `truth_table` / `print_truth_table`
  - `is_tautology`, `is_contradiction`, `is_satisfiable`
  - `find_counterexample`, `is_valid_argument` -- argument validity, decided
    completely by brute-force truth table
  - `is_sound_argument(premises, conclusion, assignment)` -- valid AND every
    premise is true under the given truth values (soundness isn't decidable
    from the formulas alone, so you supply the real-world truth values)
  - `prove(premises, conclusion)` -- best-effort step-by-step proof using
    classic rules of inference (Modus Ponens, Modus Tollens, Hypothetical/
    Disjunctive Syllogism, Simplification, Conjunction, Addition, Double
    Negation, De Morgan's, Biconditional Elimination) plus goal-directed
    Conditional Proof and Indirect Proof (reductio ad absurdum); returns
    `None` if no proof is found within the search bounds -- that does *not*
    mean the argument is invalid, only that this rule set didn't find one.
  - `analyze_argument(premises, conclusion, assignment=None)` -- combines
    all of the above into one `ArgumentReport`.
- **`logic_parser.normal_forms`** -- `to_nnf`, `to_cnf`, `to_dnf` (as ASTs),
  `cnf_clauses` / `dnf_terms` (as literal lists), and `dpll_sat(expr)` -- a
  DPLL SAT solver with unit propagation and pure-literal elimination.
- **`logic_parser.main`** -- the interactive shell (`run_shell()`).

## Testing

```bash
pytest -q
```

## License

MIT -- see [LICENSE](LICENSE).
