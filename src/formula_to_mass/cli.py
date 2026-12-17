"""Command-line interface."""

from __future__ import annotations

import argparse
import sys
import textwrap
from collections.abc import Sequence

from formula_to_mass.calculations import MassResult, calculate
from formula_to_mass.errors import FormulaError
from formula_to_mass.parser import parse

# Widths chosen so the values clear the longest label and each other.
LABEL_WIDTH = 27
SYMBOL_GAP = 4


def _substitution_note(symbols: list[str]) -> list[str]:
    """Return the warning shown when a reference isotope stood in for a weight."""
    symbols_text = ", ".join(symbols)
    if len(symbols) == 1:
        sentence = (
            f"{symbols_text} has no standard atomic weight, so the mass of its "
            "most stable isotope is used instead."
        )
    else:
        sentence = (
            f"{symbols_text} have no standard atomic weight, so the masses of their "
            "most stable isotopes are used instead."
        )
    return [f"  {line}" for line in textwrap.wrap(sentence, width=68)] + [
        "  The figures above are not conventional atomic weights.",
    ]


def format_result(formula: str, result: MassResult) -> str:
    """Return the report for one formula, without a trailing newline."""
    lines = [
        formula,
        f"  {'Average molecular weight':<{LABEL_WIDTH}}{result.average_molecular_weight:.3f} g/mol",
        f"  {'Monoisotopic mass':<{LABEL_WIDTH}}{result.monoisotopic_mass:.4f} Da",
        "  Composition",
    ]
    shares = result.percentage_composition
    symbol_width = max(len(share.symbol) for share in shares)
    # Right-aligning the percentages lines up their decimal points.
    number_width = max(len(f"{share.percentage:.2f}") for share in shares)
    for share in shares:
        symbol = f"{share.symbol:<{symbol_width}}"
        lines.append(f"    {symbol}{' ' * SYMBOL_GAP}{share.percentage:>{number_width}.2f} %")

    if result.without_standard_weight:
        lines.append("")
        lines.extend(_substitution_note(result.without_standard_weight))
    return "\n".join(lines)


def main(argv: Sequence[str] | None = None) -> int:
    """Print the masses of each formula given. Returns the process exit status."""
    parser = argparse.ArgumentParser(
        prog="formula-to-mass",
        description="Calculate molecular masses and percentage composition from a chemical formula.",
    )
    parser.add_argument("formula", nargs="+", help="a chemical formula, for example CuSO4.5H2O")
    arguments = parser.parse_args(argv)

    status = 0
    for index, formula in enumerate(arguments.formula):
        if index:
            print()
        try:
            print(format_result(formula, calculate(parse(formula))))
        except FormulaError as error:
            print(f"formula-to-mass: {formula}: {error}", file=sys.stderr)
            status = 1
    return status


if __name__ == "__main__":
    sys.exit(main())
