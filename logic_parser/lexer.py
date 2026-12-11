#!/usr/bin/env python3
"""A simple lexer (tokenizer) for classical propositional logic.

Recognizes:
  - Variables:   single identifiers, e.g. p, q, x1, foo
  - Negation:    not, !, ~, ¬
  - Conjunction: and, &, ∧
  - Disjunction: or, |, ∨
  - Implication: implies, ->, →
  - Biconditional: iff, <->, ↔
  - Parentheses: ( )
"""

import re
from dataclasses import dataclass
from enum import Enum, auto


class TokenType(Enum):
  AND = auto()
  OR = auto()
  NOT = auto()
  IMPLIES = auto()
  IFF = auto()
  LPAREN = auto()
  RPAREN = auto()
  VAR = auto()
  EOF = auto()


@dataclass(frozen=True)
class Token:
  type: TokenType
  value: str
  position: int  # index into the original input string


class LexError(Exception):
  def __init__(self, message, position):
    super().__init__(f'{message} at position {position}')
    self.position = position


# Order matters: longer/multi-char operators must come before shorter ones
# that could be a prefix of them (e.g. '<->' before '-' would-be variants).
_TOKEN_SPEC = [
  (TokenType.IFF, r'<->|iff|↔'),
  (TokenType.IMPLIES, r'->|implies|→'),
  (TokenType.AND, r'&|and|∧'),
  (TokenType.OR, r'\||or|∨'),
  (TokenType.NOT, r'!|~|not|¬'),
  (TokenType.LPAREN, r'\('),
  (TokenType.RPAREN, r'\)'),
  (TokenType.VAR, r'[A-Za-z_][A-Za-z0-9_]*'),
]

_MASTER_PATTERN = re.compile(
  '|'.join(f'(?P<{t.name}_{i}>{pattern})' for i, (t, pattern) in enumerate(_TOKEN_SPEC)),
  re.IGNORECASE,
)

_WHITESPACE = re.compile(r'\s+')

# Map back from the numbered group names to their TokenType.
_GROUP_TO_TYPE = {f'{t.name}_{i}': t for i, (t, _) in enumerate(_TOKEN_SPEC)}


def tokenize(input_string):
  """Convert a propositional logic string into a list of Tokens (ending in EOF).

  Raises LexError on an unrecognized character.
  """
  tokens = []
  pos = 0
  length = len(input_string)

  while pos < length:
    ws_match = _WHITESPACE.match(input_string, pos)
    if ws_match:
      pos = ws_match.end()
      continue

    match = _MASTER_PATTERN.match(input_string, pos)
    if not match:
      raise LexError(f'Unexpected character {input_string[pos]!r}', pos)

    token_type = _GROUP_TO_TYPE[match.lastgroup]
    value = match.group()
    tokens.append(Token(token_type, value, pos))
    pos = match.end()

  tokens.append(Token(TokenType.EOF, '', pos))
  return tokens
