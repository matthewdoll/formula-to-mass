import pytest

from formula_mass.elements import ELEMENTS, UnknownElementError, WeightKind, lookup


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
