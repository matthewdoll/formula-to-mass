import pytest

from formula_mass.calculations import (
    ElementShare,
    average_molecular_weight,
    calculate,
    monoisotopic_mass,
    percentage_composition,
)
from formula_mass.parser import parse

# Hand calculations from the values in the elements module: H 1.008, C 12.011,
# O 15.999, Na 22.98976928, Cl 35.45, S 32.06, Cu 63.546, and the isotopes
# 1H 1.007825031898, 12C 12, 16O 15.99491461926, 23Na 22.98976928195,
# 35Cl 34.968852694.


@pytest.mark.parametrize(
    ("formula", "expected"),
    [
        ("H2O", 2 * 1.008 + 15.999),
        ("NaCl", 22.98976928 + 35.45),
        ("C6H12O6", 6 * 12.011 + 12 * 1.008 + 6 * 15.999),
        ("CuSO4.5H2O", 63.546 + 32.06 + 9 * 15.999 + 10 * 1.008),
    ],
)
def test_average_molecular_weight(formula: str, expected: float) -> None:
    assert average_molecular_weight(parse(formula)) == pytest.approx(expected, abs=1e-9)


@pytest.mark.parametrize(
    ("formula", "expected"),
    [
        ("H2O", 2 * 1.007825031898 + 15.99491461926),
        ("NaCl", 22.98976928195 + 34.968852694),
        ("C6H12O6", 6 * 12.0 + 12 * 1.007825031898 + 6 * 15.99491461926),
    ],
)
def test_monoisotopic_mass(formula: str, expected: float) -> None:
    assert monoisotopic_mass(parse(formula)) == pytest.approx(expected, abs=1e-9)


def test_monoisotopic_mass_is_below_average_for_chlorine() -> None:
    # 37Cl is 24 % of natural chlorine, so the average sits well above 35Cl.
    composition = parse("Cl2")
    assert average_molecular_weight(composition) - monoisotopic_mass(composition) > 0.9


def test_percentage_composition_of_water() -> None:
    shares = percentage_composition(parse("H2O"))
    assert [share.symbol for share in shares] == ["H", "O"]
    assert shares[0] == ElementShare("H", 2, pytest.approx(2.016), pytest.approx(11.19, abs=0.01))
    assert shares[1].percentage == pytest.approx(88.81, abs=0.01)


@pytest.mark.parametrize("formula", ["H2O", "K4[Fe(CN)6]", "Al2(SO4)3.18H2O", "He"])
def test_percentages_sum_to_one_hundred(formula: str) -> None:
    shares = percentage_composition(parse(formula))
    assert sum(share.percentage for share in shares) == pytest.approx(100.0)


def test_calculate_gathers_everything() -> None:
    result = calculate(parse("NaCl"))
    assert result.average_molecular_weight == pytest.approx(58.44, abs=0.001)
    assert result.monoisotopic_mass == pytest.approx(57.9586, abs=0.0001)
    assert [share.symbol for share in result.percentage_composition] == ["Na", "Cl"]
    assert result.without_standard_weight == []


def test_element_without_standard_weight_is_substituted_and_reported() -> None:
    # Pertechnetate. 97Tc is 96.90636072 in the table.
    result = calculate(parse("TcO4"))
    assert result.without_standard_weight == ["Tc"]
    assert result.average_molecular_weight == pytest.approx(96.90636072 + 4 * 15.999, abs=1e-6)
    assert result.percentage_composition[0].mass == pytest.approx(96.90636072, abs=1e-6)


def test_every_flagged_element_is_listed_once_in_formula_order() -> None:
    assert calculate(parse("UO2.PuO2.TcO4.Tc")).without_standard_weight == ["Pu", "Tc"]
