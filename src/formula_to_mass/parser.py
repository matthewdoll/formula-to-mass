"""Turn a formula into the number of atoms of each element.

The grammar, with the tokeniser's token kinds in capitals:

    formula := part ( DOT part )*
    part    := NUMBER? item+
    item    := ( ELEMENT | label | OPEN item+ CLOSE ) NUMBER?
    label   := OPEN NUMBER ELEMENT CLOSE

A label names one isotope, as in [13C]. A NUMBER can never start an item,
so an OPEN followed by a NUMBER is unambiguously a label, and one token of
lookahead past the OPEN is enough to choose. The ELEMENTs D and T are not
elements but the IUPAC symbols for the labels [2H] and [3H].

Each rule is one method of _Parser. A method is entered with the cursor on
the first token of its rule and leaves it just past the last token it
consumed; it stops only at a token it does not own, which is a CLOSE, a DOT
or the end of the input. That makes bracket matching the job of whichever
method consumed the OPEN.
"""

from __future__ import annotations

from formula_to_mass.elements import lookup
from formula_to_mass.errors import ParseError, UnbalancedBracketError
from formula_to_mass.isotopes import ISOTOPE_SYMBOLS, isotope_mass, label
from formula_to_mass.tokeniser import Token, TokenKind, tokenise

# Atom count by key, in order of first appearance in the formula. A key is an
# element symbol for atoms of natural isotopic composition, or a label such as
# "[13C]" for atoms of one isotope, so the two are counted separately.
Composition = dict[str, int]

MATCHING_BRACKET = {"(": ")", "[": "]"}


def parse(formula: str) -> Composition:
    """Return the atom count of each element, and of each labelled isotope, in the formula.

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
        if token.kind is TokenKind.ELEMENT and token.text in ISOTOPE_SYMBOLS:
            composition = {label(*ISOTOPE_SYMBOLS[token.text]): 1}
        elif token.kind is TokenKind.ELEMENT:
            composition = {lookup(token.text).symbol: 1}
        elif (number := self.peek()) is not None and number.kind is TokenKind.NUMBER:
            composition = {self.label(): 1}
            self.close(token)
        else:
            composition = self.items()
            self.close(token)
        if (count := self.peek()) is not None and count.kind is TokenKind.NUMBER:
            composition = _scale(composition, int(self.take().text))
        return composition

    def label(self) -> str:
        """Consume the NUMBER and ELEMENT inside a label and return its composition key.

        The caller has already taken the OPEN and closes the label itself, so a
        count inside the brackets, as in [13C6], is reported by close().
        """
        mass_number = int(self.take().text)
        token = self.peek()
        if token is None or token.kind is not TokenKind.ELEMENT:
            found = "end of formula" if token is None else repr(token.text)
            raise ParseError(f"expected an element but found {found}", self.position())
        symbol = lookup(self.take().text).symbol
        # Checked here, as element symbols are, so an impossible nuclide is a
        # parse error rather than a failure later in the calculation.
        isotope_mass(symbol, mass_number)
        return label(symbol, mass_number)

    def close(self, opening: Token) -> None:
        """Consume the CLOSE that matches an OPEN, or explain why there is none."""
        expected = MATCHING_BRACKET[opening.text]
        token = self.peek()
        if token is None:
            raise UnbalancedBracketError(f"no closing bracket for {opening.text!r}", opening.position)
        if token.kind is TokenKind.CLOSE and token.text != expected:
            raise UnbalancedBracketError(
                f"{opening.text!r} opened at position {opening.position} is closed by {token.text!r}",
                token.position,
            )
        if token.kind is not TokenKind.CLOSE:
            raise ParseError(f"expected {expected!r} but found {token.text!r}", token.position)
        self.take()
