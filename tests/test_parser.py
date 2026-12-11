import pytest

from logic_parser.parser import ParseError, parse


def test_and_binds_tighter_than_or():
  assert str(parse('p | q & r')) == '(p | (q & r))'


def test_implies_is_right_associative():
  assert str(parse('p -> q -> r')) == '(p -> (q -> r))'


def test_iff_is_lowest_precedence():
  assert str(parse('p <-> q -> r')) == '(p <-> (q -> r))'


def test_not_is_right_associative_and_highest_precedence():
  assert str(parse('!!p')) == '!!p'
  assert str(parse('!p & q')) == '(!p & q)'


def test_parentheses_override_precedence():
  assert str(parse('(p | q) & r')) == '((p | q) & r)'


def test_word_and_symbolic_operators_parse_the_same():
  assert str(parse('p and q')) == str(parse('p & q'))
  assert str(parse('p implies q')) == str(parse('p -> q'))


def test_unbalanced_parentheses_raises_parse_error():
  with pytest.raises(ParseError):
    parse('(p & q')


def test_trailing_tokens_raise_parse_error():
  with pytest.raises(ParseError):
    parse('p q')


def test_missing_operand_raises_parse_error():
  with pytest.raises(ParseError):
    parse('p &')
