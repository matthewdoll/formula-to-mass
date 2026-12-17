"""Split a formula string into tokens.

The tokeniser only classifies characters. Whether an element symbol exists,
or brackets balance, is decided by the parser.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum

from formula_to_mass.errors import EmptyFormulaError, InvalidCharacterError

OPEN_BRACKETS = "(["
CLOSE_BRACKETS = ")]"
# The middle dot is the typographic form used in printed hydrate formulae.
HYDRATE_DOTS = ".·"


class TokenKind(Enum):
    ELEMENT = "element"
    NUMBER = "number"
    OPEN = "open"
    CLOSE = "close"
    DOT = "dot"


@dataclass(frozen=True)
class Token:
    kind: TokenKind
    # The literal characters from the input, so a NUMBER holds "12" not 12.
    text: str
    # Index of the first character in the input, for error messages.
    position: int


def tokenise(formula: str) -> list[Token]:
    """Return the tokens of a formula in order.

    Raises:
        EmptyFormulaError: if the formula is empty or whitespace.
        InvalidCharacterError: for any character that cannot start a token,
            including a number with a leading zero.
    """
    formula = formula.strip()
    if not formula:
        raise EmptyFormulaError("no formula given")

    tokens: list[Token] = []
    i = 0
    while i < len(formula):
        char = formula[i]
        if char.isupper() and char.isascii():
            # A symbol is one capital letter plus at most one lower-case
            # letter, so Co is cobalt and CO is carbon then oxygen.
            end = i + 1
            if end < len(formula) and formula[end].islower() and formula[end].isascii():
                end += 1
            tokens.append(Token(TokenKind.ELEMENT, formula[i:end], i))
        elif char.isdigit() and char.isascii():
            # Rejecting a leading zero here means the parser can take every
            # count to be at least one.
            if char == "0":
                raise InvalidCharacterError(char, i)
            end = i + 1
            while end < len(formula) and formula[end].isdigit() and formula[end].isascii():
                end += 1
            tokens.append(Token(TokenKind.NUMBER, formula[i:end], i))
        elif char in OPEN_BRACKETS:
            end = i + 1
            tokens.append(Token(TokenKind.OPEN, char, i))
        elif char in CLOSE_BRACKETS:
            end = i + 1
            tokens.append(Token(TokenKind.CLOSE, char, i))
        elif char in HYDRATE_DOTS:
            end = i + 1
            tokens.append(Token(TokenKind.DOT, char, i))
        else:
            raise InvalidCharacterError(char, i)
        i = end
    return tokens
