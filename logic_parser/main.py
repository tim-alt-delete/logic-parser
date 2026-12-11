#!/usr/bin/env python3
"""Interactive shell for tokenizing, parsing, and checking propositional logic.

Two input styles:

  <formula>
      Tokenize and parse a single formula, e.g.  (p and q) -> r

  <premise>; <premise>; ... |- <conclusion>
      Check whether the argument is valid (does the conclusion follow from
      the premises?), show a step-by-step proof when one is found, and --
      if you also supply truth values -- whether it's sound.
      e.g.  p -> q; p |- q
            p -> q; p |- q ;; p=true, q=true
"""

from .lexer import LexError, tokenize
from .parser import ParseError, Parser, parse
from .inference import analyze_argument

HELP = """Commands:
  <formula>                                Tokenize and parse a single formula.
  <premise>; <premise>; ... |- <conclusion>
                                            Check validity, attempt a proof, and
                                            (optionally) soundness for an argument.
  ... |- ... ;; name=true, name=false, ...  Same, plus a soundness check using the
                                            given truth values for each variable.
  help                                      Show this message.
  exit / quit                               Leave the shell.
"""


def _parse_assignment(text):
  assignment = {}
  for part in text.split(','):
    part = part.strip()
    if not part:
      continue
    name, sep, value = part.partition('=')
    if not sep:
      raise ValueError(f'Expected name=true/false, got {part!r}')
    name = name.strip()
    value = value.strip().lower()
    if value not in ('true', 'false'):
      raise ValueError(f'Invalid truth value {value!r} for {name!r} (expected true/false)')
    assignment[name] = (value == 'true')
  return assignment


def _handle_argument(command):
  premises_part, _, rest = command.partition('|-')
  conclusion_part, _, assignment_part = rest.partition(';;')
  premise_strs = [s.strip() for s in premises_part.split(';') if s.strip()]
  conclusion_str = conclusion_part.strip()
  try:
    premises = [parse(s) for s in premise_strs]
    conclusion = parse(conclusion_str)
    assignment = _parse_assignment(assignment_part) if assignment_part.strip() else None
    print(analyze_argument(premises, conclusion, assignment))
  except (LexError, ParseError) as err:
    print(f'Error parsing argument: {err}')
  except ValueError as err:
    print(f'Error: {err}')


def _handle_formula(command):
  try:
    tokens = tokenize(command)
    for token in tokens:
      print(token)
    ast = Parser(tokens).parse()
    print(f'=> {ast}')
  except LexError as err:
    print(f'LexError: {err}')
  except ParseError as err:
    print(f'ParseError: {err}')


def run_shell():
  print("Propositional logic shell. Type 'help' for commands, 'exit' to quit.")
  while True:
    try:
      command = input('> ')
      stripped = command.strip()
      if stripped in ('exit', 'quit'):
        break
      if stripped == 'help':
        print(HELP)
        continue
      if '|-' in command:
        _handle_argument(command)
      else:
        _handle_formula(command)
    except EOFError:
      break


if __name__ == '__main__':
  run_shell()
