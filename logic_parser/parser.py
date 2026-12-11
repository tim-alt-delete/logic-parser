#!/usr/bin/env python3
"""A recursive-descent parser for classical propositional logic.

Grammar (lowest to highest precedence), matching the usual conventions:

  iff     -> implies ('<->' implies)*          (left-associative)
  implies -> or ('->' implies)?                (right-associative)
  or      -> and ('|' and)*                    (left-associative)
  and     -> not ('&' not)*                    (left-associative)
  not     -> '!' not | atom                     (right-associative, unary)
  atom    -> VAR | '(' iff ')'

Produces an AST of Var / Not / And / Or / Implies / Iff nodes.
"""

from dataclasses import dataclass

from .lexer import LexError, TokenType, tokenize


class ParseError(Exception):
  def __init__(self, message, position):
    super().__init__(f'{message} at position {position}')
    self.position = position


# --- AST node types -------------------------------------------------------

class Expr:
  """Base class for all AST nodes."""


@dataclass(frozen=True)
class Var(Expr):
  name: str

  def __str__(self):
    return self.name


@dataclass(frozen=True)
class Not(Expr):
  operand: Expr

  def __str__(self):
    return f'!{_parenthesize_if_binary(self.operand)}'


@dataclass(frozen=True)
class And(Expr):
  left: Expr
  right: Expr

  def __str__(self):
    return f'({self.left} & {self.right})'


@dataclass(frozen=True)
class Or(Expr):
  left: Expr
  right: Expr

  def __str__(self):
    return f'({self.left} | {self.right})'


@dataclass(frozen=True)
class Implies(Expr):
  left: Expr
  right: Expr

  def __str__(self):
    return f'({self.left} -> {self.right})'


@dataclass(frozen=True)
class Iff(Expr):
  left: Expr
  right: Expr

  def __str__(self):
    return f'({self.left} <-> {self.right})'


def _parenthesize_if_binary(expr):
  return f'({expr})' if isinstance(expr, (And, Or, Implies, Iff)) else str(expr)


# --- Parser ----------------------------------------------------------------

class Parser:
  """Recursive-descent parser over a list of Tokens produced by lexer.tokenize."""

  def __init__(self, tokens):
    self._tokens = tokens
    self._pos = 0

  def _peek(self):
    return self._tokens[self._pos]

  def _advance(self):
    token = self._tokens[self._pos]
    self._pos += 1
    return token

  def _expect(self, token_type):
    token = self._peek()
    if token.type is not token_type:
      raise ParseError(f'Expected {token_type.name} but got {token.value!r}', token.position)
    return self._advance()

  def parse(self):
    expr = self._parse_iff()
    self._expect(TokenType.EOF)
    return expr

  def _parse_iff(self):
    left = self._parse_implies()
    while self._peek().type is TokenType.IFF:
      self._advance()
      right = self._parse_implies()
      left = Iff(left, right)
    return left

  def _parse_implies(self):
    left = self._parse_or()
    if self._peek().type is TokenType.IMPLIES:
      self._advance()
      right = self._parse_implies()  # right-associative
      return Implies(left, right)
    return left

  def _parse_or(self):
    left = self._parse_and()
    while self._peek().type is TokenType.OR:
      self._advance()
      right = self._parse_and()
      left = Or(left, right)
    return left

  def _parse_and(self):
    left = self._parse_not()
    while self._peek().type is TokenType.AND:
      self._advance()
      right = self._parse_not()
      left = And(left, right)
    return left

  def _parse_not(self):
    if self._peek().type is TokenType.NOT:
      self._advance()
      operand = self._parse_not()  # right-associative
      return Not(operand)
    return self._parse_atom()

  def _parse_atom(self):
    token = self._peek()
    if token.type is TokenType.VAR:
      self._advance()
      return Var(token.value)
    if token.type is TokenType.LPAREN:
      self._advance()
      expr = self._parse_iff()
      self._expect(TokenType.RPAREN)
      return expr
    raise ParseError(f'Unexpected token {token.value!r}', token.position)


def parse(input_string):
  """Tokenize and parse a propositional logic string into an AST.

  Raises LexError or ParseError on invalid input.
  """
  tokens = tokenize(input_string)
  return Parser(tokens).parse()


if __name__ == '__main__':
  import sys

  samples = sys.argv[1:] or [
    '(p and q) -> r',
    'p & !q | r',
    'p <-> q -> r',
    'not not p',
  ]
  for sample in samples:
    try:
      print(f'{sample!r} => {parse(sample)}')
    except (LexError, ParseError) as err:
      print(f'{sample!r} => error: {err}')
