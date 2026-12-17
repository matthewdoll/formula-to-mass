import pytest

from formula_to_mass.elements import ELEMENTS, UnknownElementError, WeightKind, lookup
from formula_to_mass.errors import UnknownIsotopeError
from formula_to_mass.isotopes import isotope_mass, label, split_label


def test_table_covers_all_118_elements_once() -> None:
    assert len(ELEMENTS) == 118
    assert sorted(e.atomic_number for e in ELEMENTS.values()) == list(range(1, 119))
    assert all(symbol == e.symbol for symbol, e in ELEMENTS.items())


def test_common_element_has_single_weight_and_stable_reference_isotope() -> None:
    carbon = lookup("C")
    assert carbon.name == "carbon"
    assert carbon.atomic_number == 6
    assert carbon.reference_isotope.mass_number == 12
    # Carbon-12 defines the unified atomic mass unit, so its mass is exactly 12.
    assert carbon.reference_isotope.mass == 12.0
    assert carbon.reference_isotope.abundance == pytest.approx(0.9893, abs=0.001)


def test_interval_element_stores_conventional_weight() -> None:
    chlorine = lookup("Cl")
    assert chlorine.weight_kind is WeightKind.INTERVAL
    # The CIAAW interval is [35.446, 35.457]; the conventional value is 35.45,
    # not the midpoint 35.4515.
    assert chlorine.standard_atomic_weight == 35.45
    assert chlorine.reference_isotope.mass_number == 35
    assert chlorine.reference_isotope.mass == pytest.approx(34.96885, abs=1e-5)


def test_single_valued_element_is_not_flagged() -> None:
    sodium = lookup("Na")
    assert sodium.weight_kind is WeightKind.SINGLE
    assert sodium.standard_atomic_weight == pytest.approx(22.98976928, abs=1e-8)
    # Sodium is monoisotopic, so the reference isotope accounts for everything.
    assert sodium.reference_isotope.abundance == 1.0


def test_element_without_standard_weight_is_flagged() -> None:
    technetium = lookup("Tc")
    assert technetium.weight_kind is WeightKind.NONE
    assert technetium.standard_atomic_weight is None
    # 97Tc and 98Tc have half-lives of 4.21 Ma and 4.2 Ma; the longer wins.
    assert technetium.reference_isotope.mass_number == 97
    assert technetium.reference_isotope.mass == pytest.approx(96.9064, abs=1e-4)
    # No stable isotope means no natural abundance to report.
    assert technetium.reference_isotope.abundance is None


def test_reference_isotope_is_the_most_abundant_one() -> None:
    # Tin has ten stable isotopes; 120Sn is the most abundant at about 32.6 %.
    assert lookup("Sn").reference_isotope.mass_number == 120
    # Bromine's two isotopes are nearly equal; 79Br edges 81Br at 50.7 %.
    assert lookup("Br").reference_isotope.mass_number == 79


def test_every_element_has_a_consistent_reference_isotope() -> None:
    for element in ELEMENTS.values():
        isotope = element.reference_isotope
        # The isotope mass is always within a fraction of a dalton of its mass number.
        assert abs(isotope.mass - isotope.mass_number) < 0.5
        if element.weight_kind is WeightKind.NONE:
            assert element.standard_atomic_weight is None
            assert isotope.abundance is None
        else:
            assert element.standard_atomic_weight is not None
            assert isotope.abundance is not None and 0.0 < isotope.abundance <= 1.0


@pytest.mark.parametrize("symbol", ["Xx", "c", "CL", "", "Na1"])
def test_unknown_symbol_raises(symbol: str) -> None:
    with pytest.raises(UnknownElementError) as excinfo:
        lookup(symbol)
    assert symbol in str(excinfo.value)


def test_isotope_table_agrees_with_every_reference_isotope() -> None:
    # Both tables are generated from the same AME2026 file. If they drift apart,
    # [12C] and C would give different monoisotopic masses.
    for element in ELEMENTS.values():
        isotope = element.reference_isotope
        assert isotope_mass(element.symbol, isotope.mass_number) == isotope.mass


def test_isotope_table_covers_more_than_reference_isotopes() -> None:
    # Not only the reference isotopes: radioactive 3H, minor stable 13C, and
    # 294Og, a mass AME2026 extrapolates rather than measures.
    assert isotope_mass("H", 3) == pytest.approx(3.01605, abs=1e-5)
    assert isotope_mass("C", 13) == pytest.approx(13.00335, abs=1e-5)
    assert isotope_mass("Og", 294) == pytest.approx(294.2, abs=0.1)


@pytest.mark.parametrize(
    ("symbol", "mass_number", "key"),
    [("C", 13, "[13C]"), ("H", 2, "[2H]"), ("Og", 294, "[294Og]")],
)
def test_label_round_trips(symbol: str, mass_number: int, key: str) -> None:
    assert label(symbol, mass_number) == key
    assert split_label(key) == (symbol, mass_number)


@pytest.mark.parametrize("key", ["C", "Og", "(13C)", "[C]"])
def test_split_label_rejects_anything_but_the_canonical_form(key: str) -> None:
    assert split_label(key) is None


def test_missing_isotope_names_the_element_and_mass_number() -> None:
    with pytest.raises(UnknownIsotopeError, match="carbon has no isotope with mass number 300"):
        isotope_mass("C", 300)


def test_isotope_of_unknown_element_is_an_unknown_element() -> None:
    with pytest.raises(UnknownElementError, match="'Xx'"):
        isotope_mass("Xx", 13)
