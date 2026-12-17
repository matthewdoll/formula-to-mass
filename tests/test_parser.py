import pytest

from formula_to_mass.errors import (
    EmptyFormulaError,
    FormulaError,
    InvalidCharacterError,
    ParseError,
    UnbalancedBracketError,
    UnknownElementError,
    UnknownIsotopeError,
)
from formula_to_mass.parser import parse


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


@pytest.mark.parametrize(
    ("formula", "expected"),
    [
        ("[13C]6H12O6", {"[13C]": 6, "H": 12, "O": 6}),
        ("(13C)H4", {"[13C]": 1, "H": 4}),
        ("CH3[13C]H3", {"C": 1, "H": 6, "[13C]": 1}),
        ("[2H]2[18O]", {"[2H]": 2, "[18O]": 1}),
        ("D2O", {"[2H]": 2, "O": 1}),
        ("CD3OD", {"C": 1, "[2H]": 4, "O": 1}),
        ("T2O", {"[3H]": 2, "O": 1}),
        # D and T are aliases for the labels, so they merge with them.
        ("DH[2H]", {"[2H]": 2, "H": 1}),
        ("(C[2H]3)2O", {"C": 2, "[2H]": 6, "O": 1}),
        ("CuSO4·5D2O", {"Cu": 1, "S": 1, "O": 9, "[2H]": 10}),
        # A number straight after an open bracket starts a label, not a count.
        ("(2H)2O", {"[2H]": 2, "O": 1}),
    ],
)
def test_isotope_labels(formula: str, expected: dict[str, int]) -> None:
    assert parse(formula) == expected


def test_label_keys_are_themselves_formulae() -> None:
    composition = parse("CD3[13C]H2[18O]H")
    for key, count in composition.items():
        assert parse(f"{key}{count}") == {key: count}


def test_symbols_starting_with_d_or_t_are_still_elements() -> None:
    assert parse("DyTaTcDb") == {"Dy": 1, "Ta": 1, "Tc": 1, "Db": 1}


@pytest.mark.parametrize(
    ("formula", "error", "message"),
    [
        ("[13C", UnbalancedBracketError, r"no closing bracket for '\[' at position 0"),
        ("[13C)", UnbalancedBracketError, r"'\[' opened at position 0 is closed by '\)'"),
        ("[13]", ParseError, r"expected an element but found '\]' at position 3"),
        ("[13", ParseError, r"expected an element but found end of formula at position 3"),
        ("[13C6]", ParseError, r"expected '\]' but found '6' at position 4"),
        ("[13(C)]", ParseError, r"expected an element but found '\(' at position 3"),
        ("[300C]", UnknownIsotopeError, "carbon has no isotope with mass number 300"),
        ("[13Xx]", UnknownElementError, "unknown element symbol 'Xx'"),
        # Inside a label the element must be a real one, not an alias.
        ("[13D]", UnknownElementError, "unknown element symbol 'D'"),
    ],
)
def test_invalid_isotope_labels(formula: str, error: type[FormulaError], message: str) -> None:
    with pytest.raises(error, match=message):
        parse(formula)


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
