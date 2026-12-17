# formula-to-mass

[![CI](https://github.com/matthewdoll/formula-to-mass/actions/workflows/ci.yml/badge.svg)](https://github.com/matthewdoll/formula-to-mass/actions/workflows/ci.yml)

Calculates the average molecular weight, monoisotopic mass and percentage
composition by element of a chemical formula, from the command line.

The two masses answer different questions. The average molecular weight uses
standard atomic weights, which are averages over the natural isotopic
abundances, and is the figure used to weigh out a reagent. The monoisotopic
mass uses the single most abundant isotope of each element and is the figure
compared against a peak in a high-resolution mass spectrum. The difference is
not negligible: for chloroform it is 1.46 Da, enough to identify the wrong
peak.

Formulae are parsed by a hand-written tokeniser and recursive-descent parser
rather than a regular expression or an external library, so nested brackets
and hydrates are handled by the grammar rather than by special cases, and
every rejection can name the character responsible.

## Install and usage

Requires Python 3.12 or later. There are no runtime dependencies. Install with
`pip`, which adds a `formula-to-mass` command:

```
pip install formula-to-mass
formula-to-mass H2O
```

Or run it from a clone with [uv](https://docs.astral.sh/uv/), as the examples
below do:

```
git clone https://github.com/matthewdoll/formula-to-mass
cd formula-to-mass
uv run formula-to-mass H2O
```

Simple formulae:

```
$ uv run formula-to-mass "H2O"
H2O
  Average molecular weight   18.015 g/mol
  Monoisotopic mass          18.0106 Da
  Composition
    H    11.19 %
    O    88.81 %
```

Round and square brackets, nested to any depth:

```
$ uv run formula-to-mass "K4[Fe(CN)6]"
K4[Fe(CN)6]
  Average molecular weight   368.346 g/mol
  Monoisotopic mass          367.8082 Da
  Composition
    K     42.46 %
    Fe    15.16 %
    C     19.56 %
    N     22.82 %
```

Hydrates, written with either a full stop or a middle dot:

```
$ uv run formula-to-mass "CuSO4·5H2O"
CuSO4·5H2O
  Average molecular weight   249.677 g/mol
  Monoisotopic mass          248.9342 Da
  Composition
    Cu    25.45 %
    S     12.84 %
    O     57.67 %
    H      4.04 %
```

Isotopic labels, written as the mass number and symbol in brackets. A label
means that atom is 100 % the named isotope, so its isotope mass is used for
both the average and the monoisotopic mass, and labelled atoms are listed as
their own rows in the composition:

```
$ uv run formula-to-mass "CH3[13C]H3"
CH3[13C]H3
  Average molecular weight   31.062 g/mol
  Monoisotopic mass          31.0503 Da
  Composition
    C        38.67 %
    H        19.47 %
    [13C]    41.86 %
```

`D` and `T` are accepted for deuterium and tritium, and are shown as `[2H]`
and `[3H]`:

```
$ uv run formula-to-mass "D2O"
D2O
  Average molecular weight   20.027 g/mol
  Monoisotopic mass          20.0231 Da
  Composition
    [2H]    20.11 %
    O       79.89 %
```

An element with no standard atomic weight is reported, never substituted
silently:

```
$ uv run formula-to-mass "TcO4"
TcO4
  Average molecular weight   160.902 g/mol
  Monoisotopic mass          160.8860 Da
  Composition
    Tc    60.23 %
    O     39.77 %

  Tc has no standard atomic weight, so the mass of its most stable
  isotope is used instead.
  The figures above are not conventional atomic weights.
```

Invalid input gives a message on standard error and exit status 1:

```
$ uv run formula-to-mass "Ca3(PO4"
formula-to-mass: Ca3(PO4: no closing bracket for '(' at position 3
$ uv run formula-to-mass "NaXx"
formula-to-mass: NaXx: unknown element symbol 'Xx'
```

Several formulae can be given at once. A failure on one does not stop the
others, and the exit status is 1 if any failed.

Run the tests with `uv run pytest`.

## Use as a library

The package can be installed into another project and called from Python, with
no server or API in between. Use the `pip install` command above or, from
another uv project:

```
uv add formula-to-mass
```

or, while working on both projects side by side, from a local checkout:

```
uv add --editable ../formula-to-mass
```

`parse()` turns a formula into atom counts and `calculate()` turns the counts
into the figures the command line prints:

```python
>>> from formula_to_mass import FormulaError, calculate, parse
>>> composition = parse("[13C]6H12O6")
>>> composition
{'[13C]': 6, 'H': 12, 'O': 6}
>>> result = calculate(composition)
>>> round(result.average_molecular_weight, 3), round(result.monoisotopic_mass, 4)
(186.11, 186.0835)
>>> [(share.symbol, round(share.percentage, 2)) for share in result.percentage_composition]
[('[13C]', 41.92), ('H', 6.5), ('O', 51.58)]
```

Values are unrounded floats; rounding is left to the caller. Every invalid
formula raises a subclass of `FormulaError`, which is a `ValueError`, and its
message is the one the command line prints:

```python
>>> parse("Ca3(PO4")
Traceback (most recent call last):
  ...
formula_to_mass.errors.UnbalancedBracketError: no closing bracket for '(' at position 3
```

## Data sources

All 118 elements are covered, and every nuclide AME2026 lists for them can be
used as a label. The tables in `src/formula_to_mass/elements.py` and
`src/formula_to_mass/isotopes.py` are generated by
`scripts/generate_elements.py`, which fetches and parses the published
evaluations directly, so every value is traceable and the tables can be
rebuilt when the sources are revised.

| Quantity | Source |
| --- | --- |
| Standard atomic weights | [CIAAW, Standard Atomic Weights 2024](https://ciaaw.org/atomic-weights.htm) |
| Conventional atomic weights | [CIAAW, Abridged Standard Atomic Weights 2024](https://ciaaw.org/abridged-atomic-weights.htm), quoting Prohaska et al., *Pure Appl. Chem.* **94** (2022) 573 |
| Isotopic abundances | [CIAAW, Isotopic Compositions of the Elements 2024](https://ciaaw.org/isotopic-abundances.htm) |
| Isotope masses, all nuclides | [AME2026](https://www-nds.iaea.org/amdc/ame2026/mass.mas26.txt), Huang et al., *Chinese Physics C* **50** (2026) 120002 and 120003 |
| Most stable isotopes | [CIAAW, Radioactive Elements](https://ciaaw.org/radioactive-elements.htm), from NUBASE2026 |

The NIST Atomic Weights and Isotopic Compositions database reproduces the same
CIAAW and AME evaluations in a single table, but predates the 2021 and 2024
CIAAW revisions.

Fourteen elements (H, Li, B, C, N, O, Mg, Si, S, Cl, Ar, Br, Tl, Pb) have an
isotopic composition that varies between normal terrestrial materials, and
CIAAW publishes an interval rather than a single standard atomic weight. The
conventional atomic weight is used for these, not the interval midpoint, and
they are marked in the data.

## Limitations

- Charges and structural notation are rejected. There is no syntax for
  `SO4^2-` or `*CH3`.
- An isotopic label means complete enrichment of that atom. Partial
  enrichment, such as 99 % 13C, cannot be expressed. Masses of nuclides far
  from stability are AME2026 extrapolations, not measurements.
- The average molecular weight of an interval element is the conventional
  value, which is not appropriate for work where the isotopic composition of
  the actual material matters, such as isotope-ratio measurements.
- Uncertainties are not propagated. Standard atomic weights carry an
  uncertainty in the source tables and it is discarded on import, so a
  reported figure has no error bar and its last digits may not be significant.
- Percentage composition is by mass, computed from average atomic weights. It
  is not recomputed from the monoisotopic masses.
- For elements with no stable isotope the reference isotope is the
  longest-lived one, which is a convention rather than a measurement of any
  particular sample. Above Z = 102 the AME2026 mass of that isotope is itself
  an extrapolation.
- Organic shorthand is not understood, and the failure is not always loud.
  `Ph`, `Me` and `Et` are rejected as unknown symbols, but `Ac`, `Ts` and `Cn`
  are valid symbols for actinium, tennessine and copernicium, so acetyl, tosyl
  and cyano groups written that way are parsed as elements without complaint.

## Licence

[MIT](https://github.com/matthewdoll/formula-to-mass/blob/main/LICENSE)
