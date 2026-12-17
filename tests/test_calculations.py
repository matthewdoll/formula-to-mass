import pytest

from formula_to_mass.calculations import (
    ElementShare,
    average_molecular_weight,
    calculate,
    monoisotopic_mass,
    percentage_composition,
)
from formula_to_mass.elements import lookup
from formula_to_mass.isotopes import isotope_mass
from formula_to_mass.parser import parse

# Hand calculations from the values in the elements module: H 1.008, C 12.011,
# O 15.999, Na 22.98976928, Cl 35.45, S 32.06, Cu 63.546. Monoisotopic masses
# are built from the reference isotope masses the table holds, so they follow
# the table when the mass evaluation is revised.


def reference_mass(symbol: str) -> float:
    return lookup(symbol).reference_isotope.mass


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
        ("H2O", 2 * reference_mass("H") + reference_mass("O")),
        ("NaCl", reference_mass("Na") + reference_mass("Cl")),
        ("C6H12O6", 6 * 12.0 + 12 * reference_mass("H") + 6 * reference_mass("O")),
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
    # Pertechnetate. The mass of 97Tc, technetium's reference isotope, stands in
    # for the standard atomic weight it does not have.
    technetium = reference_mass("Tc")
    result = calculate(parse("TcO4"))
    assert result.without_standard_weight == ["Tc"]
    assert result.average_molecular_weight == pytest.approx(technetium + 4 * 15.999, abs=1e-6)
    assert result.percentage_composition[0].mass == pytest.approx(technetium, abs=1e-6)


def test_every_flagged_element_is_listed_once_in_formula_order() -> None:
    assert calculate(parse("UO2.PuO2.TcO4.Tc")).without_standard_weight == ["Pu", "Tc"]


def test_monoisotopic_mass_of_labelled_glucose() -> None:
    # Uniformly 13C-labelled glucose: every carbon is 13C, the rest are the
    # ordinary reference isotopes.
    expected = 6 * isotope_mass("C", 13) + 12 * isotope_mass("H", 1) + 6 * isotope_mass("O", 16)
    assert expected == pytest.approx(186.08352, abs=1e-5)
    assert monoisotopic_mass(parse("[13C]6H12O6")) == pytest.approx(expected, abs=1e-9)


def test_labelled_atom_uses_its_isotope_mass_for_both_masses() -> None:
    # A label means 100 % enrichment, so there is no natural mixture to average.
    deuterium = isotope_mass("H", 2)
    composition = parse("D2O")
    assert average_molecular_weight(composition) == pytest.approx(2 * deuterium + 15.999, abs=1e-9)
    assert monoisotopic_mass(composition) == pytest.approx(
        2 * deuterium + lookup("O").reference_isotope.mass, abs=1e-9
    )


def test_carbon_12_label_is_exactly_twelve() -> None:
    composition = parse("[12C]")
    assert average_molecular_weight(composition) == 12.0
    assert monoisotopic_mass(composition) == 12.0


def test_labelled_atoms_get_their_own_share() -> None:
    shares = percentage_composition(parse("CH3[13C]H3"))
    assert [share.symbol for share in shares] == ["C", "H", "[13C]"]
    assert shares[2].mass == pytest.approx(isotope_mass("C", 13), abs=1e-9)
    assert sum(share.percentage for share in shares) == pytest.approx(100.0)


def test_named_radioactive_isotope_is_not_a_substitution() -> None:
    # The user chose 99Tc, so nothing stood in for a standard atomic weight.
    result = calculate(parse("[99Tc]O4"))
    assert result.without_standard_weight == []
    assert result.average_molecular_weight == pytest.approx(isotope_mass("Tc", 99) + 4 * 15.999, abs=1e-9)
