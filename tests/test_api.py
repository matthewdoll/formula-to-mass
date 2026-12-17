"""The package's top-level interface, as another project imports it."""

import pytest

import formula_to_mass
from formula_to_mass import FormulaError, calculate, parse


def test_top_level_names_are_exported():
    for name in formula_to_mass.__all__:
        assert hasattr(formula_to_mass, name), name


def test_parse_and_calculate_from_the_package_root():
    composition = parse("[13C]6H12O6")
    assert composition == {"[13C]": 6, "H": 12, "O": 6}
    result = calculate(composition)
    assert result.monoisotopic_mass == pytest.approx(186.0835, abs=1e-4)
    assert [share.symbol for share in result.percentage_composition] == ["[13C]", "H", "O"]


def test_invalid_formula_raises_formula_error():
    with pytest.raises(FormulaError, match="no closing bracket"):
        parse("Ca3(PO4")
