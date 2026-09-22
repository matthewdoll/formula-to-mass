import pytest

from formula_mass.errors import (
    EmptyFormulaError,
    FormulaError,
    InvalidCharacterError,
    ParseError,
    UnbalancedBracketError,
    UnknownElementError,
)
from formula_mass.parser import parse


@pytest.mark.parametrize(
    ("formula", "expected"),
    [
        ("H2O", {"H": 2, "O": 1}),
        ("NaCl", {"Na": 1, "Cl": 1}),
        ("C6H12O6", {"C": 6, "H": 12, "O": 6}),
        ("Ca3(PO4)2", {"Ca": 3, "P": 2, "O": 8}),
        ("K4[Fe(CN)6]", {"K": 4, "Fe": 1, "C": 6, "N": 6}),
        ("CuSO4.5H2O", {"Cu": 1, "S": 1, "O": 9, "H": 10}),
        ("CuSO4·5H2O", {"Cu": 1, "S": 1, "O": 9, "H": 10}),
    ],
)
def test_spec_examples(formula: str, expected: dict[str, int]) -> None:
    assert parse(formula) == expected


def test_single_atom() -> None:
    assert parse("He") == {"He": 1}


def test_repeated_element_is_summed() -> None:
    # Acetic acid written to show its structure.
    assert parse("CH3COOH") == {"C": 2, "H": 4, "O": 2}


def test_order_is_first_appearance() -> None:
    assert list(parse("HClO")) == ["H", "Cl", "O"]
    assert list(parse("OClH")) == ["O", "Cl", "H"]


def test_nested_groups_multiply_through() -> None:
    assert parse("[Co(NH3)6]Cl3") == {"Co": 1, "N": 6, "H": 18, "Cl": 3}
    assert parse("((CH3)3C)2O") == {"C": 8, "H": 18, "O": 1}


def test_bracket_without_count_means_one() -> None:
    assert parse("(CH3)") == parse("CH3")


def test_hydrate_without_multiplier() -> None:
    assert parse("CaSO4.H2O") == {"Ca": 1, "S": 1, "O": 5, "H": 2}


def test_several_dots() -> None:
    # Dolomite-type double salt, then a hydrate.
    assert parse("MgCO3.CaCO3.2H2O") == {"Mg": 1, "C": 2, "O": 8, "Ca": 1, "H": 4}


def test_multiplier_applies_to_whole_part_including_brackets() -> None:
    assert parse("Al2(SO4)3.18H2O") == {"Al": 2, "S": 3, "O": 30, "H": 36}


def test_unknown_element_is_reported_by_symbol() -> None:
    with pytest.raises(UnknownElementError, match="'Xx'"):
        parse("NaXx")


@pytest.mark.parametrize(
    ("formula", "position"),
    [
        ("(H2", 0),
        ("[Fe(CN)6", 0),
        ("K4[Fe(CN)6", 2),
    ],
)
def test_unclosed_bracket_reports_where_it_opened(formula: str, position: int) -> None:
    with pytest.raises(UnbalancedBracketError) as excinfo:
        parse(formula)
    assert excinfo.value.position == position


@pytest.mark.parametrize(
    ("formula", "position"),
    [
        ("H2)", 2),
        ("H2O]", 3),
        ("(H2))", 4),
        ("Ca3(PO4)2.5H2O)", 14),
    ],
)
def test_unopened_bracket_reports_its_position(formula: str, position: int) -> None:
    with pytest.raises(UnbalancedBracketError) as excinfo:
        parse(formula)
    assert excinfo.value.position == position


def test_mismatched_bracket_kinds() -> None:
    with pytest.raises(UnbalancedBracketError, match=r"'\[' opened at position 0 is closed by '\)'"):
        parse("[H2)")
    with pytest.raises(UnbalancedBracketError, match=r"'\(' opened at position 5 is closed by '\]'"):
        parse("K4[Fe(CN6]")


@pytest.mark.parametrize(
    ("formula", "position"),
    [
        ("()", 1),
        ("H2O.", 4),
        (".H2O", 0),
        ("H2O..H2O", 4),
        ("(2H)", 1),
        ("CuSO4.5", 7),
    ],
)
def test_missing_item_reports_position(formula: str, position: int) -> None:
    with pytest.raises(ParseError) as excinfo:
        parse(formula)
    assert excinfo.value.position == position


def test_dot_inside_brackets_is_rejected() -> None:
    with pytest.raises(ParseError, match=r"expected '\)' but found '\.'"):
        parse("(H2O.H2O)")


@pytest.mark.parametrize(
    ("formula", "error"),
    [
        ("", EmptyFormulaError),
        ("H2 O", InvalidCharacterError),
        ("Xx", UnknownElementError),
        ("(H2", UnbalancedBracketError),
        ("()", ParseError),
    ],
)
def test_every_failure_is_a_formula_error(formula: str, error: type[FormulaError]) -> None:
    with pytest.raises(FormulaError) as excinfo:
        parse(formula)
    assert isinstance(excinfo.value, error)
