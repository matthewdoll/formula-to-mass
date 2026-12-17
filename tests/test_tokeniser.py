import pytest

from formula_to_mass.errors import EmptyFormulaError, InvalidCharacterError
from formula_to_mass.tokeniser import Token, TokenKind, tokenise


def kinds_and_texts(formula: str) -> list[tuple[TokenKind, str]]:
    return [(token.kind, token.text) for token in tokenise(formula)]


def test_simple_formula() -> None:
    assert kinds_and_texts("H2O") == [
        (TokenKind.ELEMENT, "H"),
        (TokenKind.NUMBER, "2"),
        (TokenKind.ELEMENT, "O"),
    ]


def test_two_letter_symbol_and_multi_digit_count() -> None:
    assert kinds_and_texts("NaCl12") == [
        (TokenKind.ELEMENT, "Na"),
        (TokenKind.ELEMENT, "Cl"),
        (TokenKind.NUMBER, "12"),
    ]


def test_capital_pair_is_two_elements() -> None:
    assert kinds_and_texts("CO") == [(TokenKind.ELEMENT, "C"), (TokenKind.ELEMENT, "O")]
    assert kinds_and_texts("Co") == [(TokenKind.ELEMENT, "Co")]


def test_round_and_square_brackets_keep_their_character() -> None:
    assert kinds_and_texts("K4[Fe(CN)6]") == [
        (TokenKind.ELEMENT, "K"),
        (TokenKind.NUMBER, "4"),
        (TokenKind.OPEN, "["),
        (TokenKind.ELEMENT, "Fe"),
        (TokenKind.OPEN, "("),
        (TokenKind.ELEMENT, "C"),
        (TokenKind.ELEMENT, "N"),
        (TokenKind.CLOSE, ")"),
        (TokenKind.NUMBER, "6"),
        (TokenKind.CLOSE, "]"),
    ]


@pytest.mark.parametrize("dot", [".", "·"])
def test_hydrate_dot(dot: str) -> None:
    assert kinds_and_texts(f"CuSO4{dot}5H2O") == [
        (TokenKind.ELEMENT, "Cu"),
        (TokenKind.ELEMENT, "S"),
        (TokenKind.ELEMENT, "O"),
        (TokenKind.NUMBER, "4"),
        (TokenKind.DOT, dot),
        (TokenKind.NUMBER, "5"),
        (TokenKind.ELEMENT, "H"),
        (TokenKind.NUMBER, "2"),
        (TokenKind.ELEMENT, "O"),
    ]


def test_positions_index_the_input() -> None:
    assert tokenise("Ca3(PO4)2") == [
        Token(TokenKind.ELEMENT, "Ca", 0),
        Token(TokenKind.NUMBER, "3", 2),
        Token(TokenKind.OPEN, "(", 3),
        Token(TokenKind.ELEMENT, "P", 4),
        Token(TokenKind.ELEMENT, "O", 5),
        Token(TokenKind.NUMBER, "4", 6),
        Token(TokenKind.CLOSE, ")", 7),
        Token(TokenKind.NUMBER, "2", 8),
    ]


def test_surrounding_whitespace_is_ignored() -> None:
    assert kinds_and_texts("  H2O\n") == kinds_and_texts("H2O")


def test_unbalanced_brackets_are_not_the_tokenisers_concern() -> None:
    assert kinds_and_texts("(H2") == [
        (TokenKind.OPEN, "("),
        (TokenKind.ELEMENT, "H"),
        (TokenKind.NUMBER, "2"),
    ]


@pytest.mark.parametrize("formula", ["", "   ", "\t\n"])
def test_empty_input_raises(formula: str) -> None:
    with pytest.raises(EmptyFormulaError):
        tokenise(formula)


@pytest.mark.parametrize(
    ("formula", "character", "position"),
    [
        ("H2 O", " ", 2),
        ("h2O", "h", 0),
        ("H#", "#", 1),
        ("0", "0", 0),
        ("H02", "0", 1),
        ("H2O-", "-", 3),
        ("Ü", "Ü", 0),
    ],
)
def test_invalid_character_reports_position(formula: str, character: str, position: int) -> None:
    with pytest.raises(InvalidCharacterError) as excinfo:
        tokenise(formula)
    assert excinfo.value.character == character
    assert excinfo.value.position == position
    assert repr(character) in str(excinfo.value)
