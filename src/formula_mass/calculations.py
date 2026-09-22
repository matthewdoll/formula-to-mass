"""Masses and percentage composition from a parsed formula.

Nothing here rounds or formats; the values are full floats for the
command-line layer to present.
"""

from __future__ import annotations

from dataclasses import dataclass

from formula_mass.elements import Element, WeightKind, lookup
from formula_mass.parser import Composition


@dataclass(frozen=True)
class ElementShare:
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
    # this is empty.
    without_standard_weight: list[str]


def _average_weight(element: Element) -> float:
    if element.standard_atomic_weight is None:
        return element.reference_isotope.mass
    return element.standard_atomic_weight


def average_molecular_weight(composition: Composition) -> float:
    return sum(count * _average_weight(lookup(symbol)) for symbol, count in composition.items())


def monoisotopic_mass(composition: Composition) -> float:
    return sum(count * lookup(symbol).reference_isotope.mass for symbol, count in composition.items())


def percentage_composition(composition: Composition) -> list[ElementShare]:
    total = average_molecular_weight(composition)
    shares = []
    for symbol, count in composition.items():
        mass = count * _average_weight(lookup(symbol))
        shares.append(ElementShare(symbol, count, mass, 100 * mass / total))
    return shares


def calculate(composition: Composition) -> MassResult:
    """Return every quantity the tool reports for one composition."""
    return MassResult(
        average_molecular_weight=average_molecular_weight(composition),
        monoisotopic_mass=monoisotopic_mass(composition),
        percentage_composition=percentage_composition(composition),
        without_standard_weight=[
            symbol for symbol in composition if lookup(symbol).weight_kind is WeightKind.NONE
        ],
    )
