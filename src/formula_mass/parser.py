"""Turn a formula into the number of atoms of each element.

The grammar, with the tokeniser's token kinds in capitals:

    formula := part ( DOT part )*
    part    := NUMBER? item+
    item    := ( ELEMENT | OPEN item+ CLOSE ) NUMBER?

Each rule is one method of _Parser. A method is entered with the cursor on
the first token of its rule and leaves it just past the last token it
consumed; it stops only at a token it does not own, which is a CLOSE, a DOT
or the end of the input. That makes bracket matching the job of whichever
method consumed the OPEN.
"""

from __future__ import annotations

from formula_mass.elements import lookup
from formula_mass.errors import ParseError, UnbalancedBracketError
from formula_mass.tokeniser import Token, TokenKind, tokenise

# Element symbol to atom count, in order of first appearance in the formula.
Composition = dict[str, int]

MATCHING_BRACKET = {"(": ")", "[": "]"}


def parse(formula: str) -> Composition:
    """Return the atom count of each element in the formula.

    Raises:
        FormulaError: for any invalid input, as one of its subclasses.
    """
    return _Parser(tokenise(formula)).formula()


def _add(total: Composition, part: Composition) -> None:
    for symbol, count in part.items():
        total[symbol] = total.get(symbol, 0) + count


def _scale(composition: Composition, factor: int) -> Composition:
    return {symbol: count * factor for symbol, count in composition.items()}


class _Parser:
    def __init__(self, tokens: list[Token]) -> None:
        self.tokens = tokens
        self.index = 0

    def peek(self) -> Token | None:
        return self.tokens[self.index] if self.index < len(self.tokens) else None

    def take(self) -> Token:
        token = self.tokens[self.index]
        self.index += 1
        return token

    def position(self) -> int:
        """Position of the next token, or of the end of the input."""
        token = self.peek()
        if token is not None:
            return token.position
        last = self.tokens[-1]
        return last.position + len(last.text)

    def formula(self) -> Composition:
        total = self.part()
        while (token := self.peek()) is not None and token.kind is TokenKind.DOT:
            self.take()
            _add(total, self.part())
        # part() only stops at a DOT, a CLOSE or the end, and DOTs were consumed
        # above, so anything left is a CLOSE that nothing opened.
        if (token := self.peek()) is not None:
            raise UnbalancedBracketError(f"no opening bracket for {token.text!r}", token.position)
        return total

    def part(self) -> Composition:
        multiplier = 1
        if (token := self.peek()) is not None and token.kind is TokenKind.NUMBER:
            multiplier = int(self.take().text)
        return _scale(self.items(), multiplier)

    def items(self) -> Composition:
        composition: Composition = {}
        start = self.index
        while (token := self.peek()) is not None and token.kind in (TokenKind.ELEMENT, TokenKind.OPEN):
            _add(composition, self.item())
        if self.index == start:
            found = "end of formula" if (token := self.peek()) is None else repr(token.text)
            raise ParseError(f"expected an element or bracket but found {found}", self.position())
        return composition

    def item(self) -> Composition:
        token = self.take()
        if token.kind is TokenKind.ELEMENT:
            composition = {lookup(token.text).symbol: 1}
        else:
            composition = self.items()
            self.close(token)
        if (count := self.peek()) is not None and count.kind is TokenKind.NUMBER:
            composition = _scale(composition, int(self.take().text))
        return composition

    def close(self, opening: Token) -> None:
        """Consume the CLOSE that matches an OPEN, or explain why there is none."""
        expected = MATCHING_BRACKET[opening.text]
        token = self.peek()
        if token is None:
            raise UnbalancedBracketError(f"{opening.text!r} is never closed; opened", opening.position)
        if token.kind is TokenKind.CLOSE and token.text != expected:
            raise UnbalancedBracketError(
                f"{opening.text!r} opened at position {opening.position} is closed by {token.text!r}",
                token.position,
            )
        if token.kind is not TokenKind.CLOSE:
            raise ParseError(f"expected {expected!r} but found {token.text!r}", token.position)
        self.take()
