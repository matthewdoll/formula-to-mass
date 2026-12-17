import pytest

from formula_to_mass.cli import main


def test_report_matches_the_documented_layout(capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["CuSO4·5H2O"]) == 0
    assert capsys.readouterr().out == (
        "CuSO4·5H2O\n"
        "  Average molecular weight   249.677 g/mol\n"
        "  Monoisotopic mass          248.9342 Da\n"
        "  Composition\n"
        "    Cu    25.45 %\n"
        "    S     12.84 %\n"
        "    O     57.67 %\n"
        "    H      4.04 %\n"
    )


def test_labelled_atoms_are_their_own_rows(capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["[13C]6H12O6"]) == 0
    assert capsys.readouterr().out == (
        "[13C]6H12O6\n"
        "  Average molecular weight   186.110 g/mol\n"
        "  Monoisotopic mass          186.0835 Da\n"
        "  Composition\n"
        "    [13C]    41.92 %\n"
        "    H         6.50 %\n"
        "    O        51.58 %\n"
    )


def test_formula_is_echoed_as_written(capsys: pytest.CaptureFixture[str]) -> None:
    main(["K4[Fe(CN)6]"])
    assert capsys.readouterr().out.splitlines()[0] == "K4[Fe(CN)6]"


def test_percentages_are_aligned_on_the_decimal_point(capsys: pytest.CaptureFixture[str]) -> None:
    main(["C6H12O6"])
    composition = capsys.readouterr().out.splitlines()[4:]
    assert len({line.index(".") for line in composition}) == 1


def test_note_when_a_result_depends_on_a_reference_isotope(capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["TcO4"]) == 0
    output = capsys.readouterr().out
    assert "Tc has no standard atomic weight" in output
    assert "not conventional atomic weights" in output


def test_note_is_plural_and_lists_every_flagged_element(capsys: pytest.CaptureFixture[str]) -> None:
    main(["UO2.PuO2.TcO4"])
    assert "Pu, Tc have no standard atomic weight" in capsys.readouterr().out


def test_no_note_for_ordinary_formulae(capsys: pytest.CaptureFixture[str]) -> None:
    main(["H2O"])
    assert "standard atomic weight" not in capsys.readouterr().out


@pytest.mark.parametrize(
    ("formula", "message"),
    [
        ("Xx", "unknown element symbol 'Xx'"),
        ("H2 O", "invalid character ' ' at position 2"),
        ("(H2", "no closing bracket for '(' at position 0"),
        ("H2O)", "no opening bracket for ')' at position 3"),
        ("", "no formula given"),
        ("()", "expected an element or bracket but found ')' at position 1"),
        ("[300C]", "carbon has no isotope with mass number 300"),
    ],
)
def test_invalid_input_is_a_message_on_stderr(
    formula: str, message: str, capsys: pytest.CaptureFixture[str]
) -> None:
    assert main([formula]) == 1
    captured = capsys.readouterr()
    assert captured.out == ""
    assert captured.err == f"formula-to-mass: {formula}: {message}\n"


def test_several_formulae_are_separated_by_a_blank_line(capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["H2O", "NaCl"]) == 0
    output = capsys.readouterr().out
    assert output.count("Average molecular weight") == 2
    assert "\n\nNaCl\n" in output


def test_one_bad_formula_does_not_stop_the_others(capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["H2O", "Xx", "NaCl"]) == 1
    captured = capsys.readouterr()
    assert captured.out.count("Average molecular weight") == 2
    assert "unknown element symbol 'Xx'" in captured.err


def test_missing_argument_exits_with_usage(capsys: pytest.CaptureFixture[str]) -> None:
    with pytest.raises(SystemExit) as excinfo:
        main([])
    assert excinfo.value.code == 2
    assert "usage: formula-to-mass" in capsys.readouterr().err
