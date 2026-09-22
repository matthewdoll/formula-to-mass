"""Exceptions raised for invalid formulae.

All of them derive from FormulaError so the command-line layer can catch one
type and print its message.
"""


class FormulaError(ValueError):
    """Base class for every error a formula can cause."""


class EmptyFormulaError(FormulaError):
    """Raised when the input contains no formula."""


class InvalidCharacterError(FormulaError):
    """Raised when the input contains a character that cannot start a token."""

    def __init__(self, character: str, position: int) -> None:
        self.character = character
        self.position = position
        super().__init__(f"invalid character {character!r} at position {position}")


class UnknownElementError(FormulaError):
    """Raised when a symbol does not name any of the 118 elements."""
