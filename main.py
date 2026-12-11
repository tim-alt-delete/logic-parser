#!/usr/bin/env python3
"""Interactive shell for tokenizing and parsing propositional logic."""

from lexer import LexError, tokenize
from parser import ParseError, Parser


def run_shell():
  while True:
    try:
      command = input('> ')
      if command in ('exit', 'quit'):
        break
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
    except EOFError:
      break


if __name__ == '__main__':
  run_shell()
