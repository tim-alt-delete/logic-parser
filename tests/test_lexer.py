import pytest

from logic_parser.lexer import LexError, TokenType, tokenize


def _types(tokens):
  return [t.type for t in tokens]


def test_word_operators():
  tokens = tokenize('p and q or not r implies s iff t')
  assert _types(tokens) == [
    TokenType.VAR, TokenType.AND, TokenType.VAR, TokenType.OR,
    TokenType.NOT, TokenType.VAR, TokenType.IMPLIES, TokenType.VAR,
    TokenType.IFF, TokenType.VAR, TokenType.EOF,
  ]


def test_symbolic_operators():
  tokens = tokenize('!p & q | r -> s <-> t')
  assert _types(tokens) == [
    TokenType.NOT, TokenType.VAR, TokenType.AND, TokenType.VAR, TokenType.OR,
    TokenType.VAR, TokenType.IMPLIES, TokenType.VAR, TokenType.IFF,
    TokenType.VAR, TokenType.EOF,
  ]


def test_unicode_operators():
  tokens = tokenize('¬p ∧ q ∨ r → s ↔ t')
  assert _types(tokens) == [
    TokenType.NOT, TokenType.VAR, TokenType.AND, TokenType.VAR, TokenType.OR,
    TokenType.VAR, TokenType.IMPLIES, TokenType.VAR, TokenType.IFF,
    TokenType.VAR, TokenType.EOF,
  ]


def test_parentheses_and_whitespace():
  tokens = tokenize('  ( p   )  ')
  assert _types(tokens) == [TokenType.LPAREN, TokenType.VAR, TokenType.RPAREN, TokenType.EOF]


def test_multi_char_operator_is_not_split():
  # '<->' must lex as one IFF token, not '<' then '-' then '>'.
  tokens = tokenize('p<->q')
  assert _types(tokens) == [TokenType.VAR, TokenType.IFF, TokenType.VAR, TokenType.EOF]
  assert tokens[1].value == '<->'


def test_token_positions():
  tokens = tokenize('p -> q')
  assert [t.position for t in tokens] == [0, 2, 5, 6]


def test_lex_error_reports_offending_character_and_position():
  with pytest.raises(LexError) as exc_info:
    tokenize('p @ q')
  assert exc_info.value.position == 2
