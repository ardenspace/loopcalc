"""Task 1.5 — CLI wrapper & error contract (R13, R24).

Subprocess-level tests: we invoke `python3 calc.py ...` as a real process and
assert exact stdout/stderr/exit-code so the acceptance criteria are checked end
to end — including "nothing on stdout when error" and "no traceback on stderr".
"""

import pathlib
import subprocess
import sys

CALC = str(pathlib.Path(__file__).resolve().parent.parent / "calc.py")


def run(*args):
    return subprocess.run(
        [sys.executable, CALC, *args],
        capture_output=True,
        text=True,
    )


def test_success_single_arg_prints_result_only():
    proc = run("2 + 3 * 4")
    assert proc.stdout == "14\n"
    assert proc.stderr == ""
    assert proc.returncode == 0


def test_multiple_argv_joined_with_single_spaces():
    proc = run("2", "+", "3")
    assert proc.stdout == "5\n"
    assert proc.stderr == ""
    assert proc.returncode == 0


def test_argv_join_matches_single_string_form():
    # `calc "2 + 3"` and `calc 2 + 3` must evaluate the same expression (R24).
    assert run("2 + 3").stdout == run("2", "+", "3").stdout


def test_divide_by_zero_error_contract():
    proc = run("1 / 0")
    assert proc.stdout == ""
    assert proc.stderr == "error: divide by zero\n"
    assert proc.returncode == 1


def test_no_arguments_is_unexpected_eof():
    proc = run()
    assert proc.stdout == ""
    assert proc.stderr == "error: unexpected end of input\n"
    assert proc.returncode == 1


def test_whitespace_only_argument_is_unexpected_eof():
    proc = run("   ")
    assert proc.stdout == ""
    assert proc.stderr == "error: unexpected end of input\n"
    assert proc.returncode == 1


def test_error_writes_exactly_one_line_to_stderr():
    proc = run("1 / 0")
    assert proc.stdout == ""
    assert proc.returncode == 1
    # exactly one line: one trailing newline, no interior newlines.
    assert proc.stderr.count("\n") == 1
    assert proc.stderr.endswith("\n")


def test_no_traceback_on_domain_error():
    proc = run("1 / 0")
    assert "Traceback" not in proc.stderr
    assert "CalcError" not in proc.stderr


def test_illegal_character_error_contract():
    proc = run("2 & 3")
    assert proc.stdout == ""
    assert proc.stderr == "error: unexpected character '&'\n"
    assert proc.returncode == 1
    assert "Traceback" not in proc.stderr
