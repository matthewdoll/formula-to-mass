"""Molecular mass and percentage composition from a chemical formula.

The library interface is parse() and calculate():

    >>> from formula_to_mass import calculate, parse
    >>> result = calculate(parse("H2O"))
    >>> round(result.monoisotopic_mass, 4)
    18.0106

parse() raises a subclass of FormulaError for any invalid formula.
"""

from formula_to_mass.calculations import ElementShare, MassResult, calculate
from formula_to_mass.cli import main
from formula_to_mass.errors import FormulaError
from formula_to_mass.parser import Composition, parse

__all__ = [
    "Composition",
    "ElementShare",
    "FormulaError",
    "MassResult",
    "calculate",
    "main",
    "parse",
]
