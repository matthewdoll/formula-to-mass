"""Masses and percentage composition from a parsed formula.

Nothing here rounds or formats; the values are full floats for the
command-line layer to present.
"""

from __future__ import annotations

from dataclasses import dataclass

from formula_to_mass.elements import WeightKind, lookup
from formula_to_mass.isotopes import isotope_mass, split_label
from formula_to_mass.parser import Composition


@dataclass(frozen=True)
class ElementShare:
    # The composition key: an element symbol, or a label such as "[13C]".
    symbol: str
    count: int
    # Contribution to the average molecular weight, in daltons.
    mass: float
    percentage: float


@dataclass(frozen=True)
class MassResult:
    average_molecular_weight: float
    monoisotopic_mass: float
    # In formula order, summing to 100 within floating-point error.
    percentage_composition: list[ElementShare]
    # Symbols whose reference isotope mass stood in for a standard atomic
    # weight. The average weight and percentages are conventional only if
    # this is empty. Labelled atoms are never listed: their isotope was named.
    without_standard_weight: list[str]


def _atom_masses(key: str) -> tuple[float, float]:
    """Return the average and the monoisotopic mass of one atom of a composition key."""
    if (nuclide := split_label(key)) is not None:
        # A labelled atom is that isotope alone, so there is no natural mixture
        # to average over and both masses are the isotope's own.
        mass = isotope_mass(*nuclide)
        return mass, mass
    element = lookup(key)
    monoisotopic = element.reference_isotope.mass
    if element.standard_atomic_weight is None:
        return monoisotopic, monoisotopic
    return element.standard_atomic_weight, monoisotopic


def average_molecular_weight(composition: Composition) -> float:
    return sum(count * _atom_masses(key)[0] for key, count in composition.items())


def monoisotopic_mass(composition: Composition) -> float:
    return sum(count * _atom_masses(key)[1] for key, count in composition.items())


def percentage_composition(composition: Composition) -> list[ElementShare]:
    total = average_molecular_weight(composition)
    shares = []
    for key, count in composition.items():
        mass = count * _atom_masses(key)[0]
        shares.append(ElementShare(key, count, mass, 100 * mass / total))
    return shares


def calculate(composition: Composition) -> MassResult:
    """Return every quantity the tool reports for one composition."""
    return MassResult(
        average_molecular_weight=average_molecular_weight(composition),
        monoisotopic_mass=monoisotopic_mass(composition),
        percentage_composition=percentage_composition(composition),
        without_standard_weight=[
            key
            for key in composition
            if split_label(key) is None and lookup(key).weight_kind is WeightKind.NONE
        ],
    )
