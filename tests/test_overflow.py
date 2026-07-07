"""Task 2.2 — numeric-overflow / magnitude safety net (template 5).

Covers R20, R21, R23, R27, R28, R29, R32, R36. No value (literal, intermediate,
or final) may exceed sys.float_info.max in magnitude, be non-finite (inf/nan), or
be non-real (complex). `^` overflow is predicted BEFORE computing (log/digit-count
reasoning) so astronomically large powers are rejected in bounded time without
ever building the value. Over-long integer literals are rejected by digit count
before int() is ever called. `0^-n` is divide-by-zero (template 1), NOT overflow.
A base of magnitude <= 1 with a huge exponent is a valid result, not an overflow.
Parsing precedes evaluation, so a syntax error always beats an overflow error.

Hang / timing criteria are enforced with a hard wall-clock subprocess timeout: a
true hang (or an uncaught exception, or a traceback) is a test failure.
"""

import random
import subprocess
import sys
from pathlib import Path

import pytest

from calc import (
    CalcError,
    TEMPLATE_DIVIDE_BY_ZERO,
    TEMPLATE_NUMERIC_OVERFLOW,
    TEMPLATE_UNEXPECTED_CHAR,
    evaluate,
)

CALC = str(Path(__file__).resolve().parents[1] / "calc.py")

# The five (and only five) authoritative template renderings.
_ERROR_PREFIXES = (
    "error: divide by zero",
    "error: unexpected end of input",
    "error: unexpected character '",  # carries the offending char
    "error: unbalanced parentheses",
    "error: numeric overflow",
)


def run_cli(expr, timeout=1.0):
    """Run `python calc.py <expr>` under a hard wall-clock timeout.

    Returns the CompletedProcess, or None if it timed out (a hang).
    """
    try:
        return subprocess.run(
            [sys.executable, CALC, expr],
            capture_output=True,
            text=True,
            timeout=timeout,
        )
    except subprocess.TimeoutExpired:
        return None


def is_typed_error(stderr):
    line = stderr.rstrip("\n")
    if "\n" in line:  # exactly one line of output
        return False
    return any(line.startswith(p) for p in _ERROR_PREFIXES)


# --- exact-value acceptance (in-process) ------------------------------------

def test_2_1000_computes_exactly():
    # R27: within range -> exact 302-digit integer, not an error.
    result = evaluate("2^1000")
    assert result == 2 ** 1000
    assert isinstance(result, int)


def test_2_2000_overflows():
    # R21: integer power over the magnitude bound.
    with pytest.raises(CalcError) as exc:
        evaluate("2^2000")
    assert exc.value.template == TEMPLATE_NUMERIC_OVERFLOW


def test_10_400_overflows():
    # R21: integer result over float_info.max.
    with pytest.raises(CalcError) as exc:
        evaluate("10 ^ 400")
    assert exc.value.template == TEMPLATE_NUMERIC_OVERFLOW


def test_float_power_overflow_error_mapped():
    # R21: float `**` raises OverflowError -> mapped to template 5, not uncaught.
    with pytest.raises(CalcError) as exc:
        evaluate("1.5 ^ 100000")
    assert exc.value.template == TEMPLATE_NUMERIC_OVERFLOW


def test_negative_base_fractional_exponent_is_complex():
    # R21: (-4)^0.5 is non-real (complex) -> overflow.
    with pytest.raises(CalcError) as exc:
        evaluate("(-4)^0.5")
    assert exc.value.template == TEMPLATE_NUMERIC_OVERFLOW


def test_zero_negative_power_is_divide_by_zero():
    # R23: 0^-1 -> template 1 (divide by zero), NOT overflow.
    with pytest.raises(CalcError) as exc:
        evaluate("0^-1")
    assert exc.value.template == TEMPLATE_DIVIDE_BY_ZERO


def test_400_digit_literal_overflows_without_valueerror():
    # R28: rejected by digit count, no ValueError, no oversized int constructed.
    with pytest.raises(CalcError) as exc:
        evaluate("9" * 400)
    assert exc.value.template == TEMPLATE_NUMERIC_OVERFLOW


def test_leading_zero_padded_small_literal_is_its_value():
    # R28/R20: a literal padded with thousands of leading zeros has a TINY
    # magnitude — it is its small value (000...05 == 5), NOT an overflow. The
    # guard counts SIGNIFICANT digits, but int() was called on the raw string,
    # which trips CPython's 4300-digit cap and raised an uncaught ValueError.
    # The fixed guard must feed int() the significant part only, so the value
    # comes back correct and no over-cap string ever reaches int().
    assert evaluate("0" * 5000 + "5") == 5
    assert evaluate("0" * 5000) == 0
    assert evaluate("0" * 5000 + "7") == 7


def test_huge_magnitude_with_trailing_zeros_overflows():
    # R28: 5 followed by 5000 zeros is genuinely out of range -> template 5,
    # still with NO ValueError (rejected by significant-digit count, not int()).
    with pytest.raises(CalcError) as exc:
        evaluate("5" + "0" * 5000)
    assert exc.value.template == TEMPLATE_NUMERIC_OVERFLOW


def test_leading_zero_padded_literal_cli_no_traceback():
    # R20: the live reproduction — a 5001-char leading-zero literal must not
    # crash. Its value is 5, so the CLI prints "5" and exits 0 (no traceback).
    p = run_cli("0" * 5000 + "5", timeout=1.0)
    assert p is not None
    assert "Traceback" not in p.stderr
    assert p.returncode == 0
    assert p.stdout.strip() == "5"


def test_magnitude_le_one_huge_exponent_is_valid():
    # R32: |base| <= 1 with a huge exponent is a value, not an overflow.
    assert evaluate("1^5000") == 1
    assert evaluate("0^5000") == 0
    assert evaluate("(-1)^100000") == 1


def test_syntax_error_beats_overflow():
    # R36: parsing precedes evaluation; the '@' is reported, not the overflow.
    with pytest.raises(CalcError) as exc:
        evaluate("2^9999 @")
    assert exc.value.template == TEMPLATE_UNEXPECTED_CHAR
    assert exc.value.char == "@"


def test_message_renders_numeric_overflow():
    assert CalcError(TEMPLATE_NUMERIC_OVERFLOW).message() == "error: numeric overflow"


# --- hang / timing acceptance (hard wall-clock timeout) ---------------------

def test_9_9_9_rejected_under_one_second():
    # R29: 9^9^9 -> template 5 in bounded time (pre-checked, no hang).
    p = run_cli("9^9^9", timeout=1.0)
    assert p is not None, "9^9^9 hung (>1s) instead of a bounded-time rejection"
    assert p.returncode == 1
    assert p.stdout == ""
    assert p.stderr.rstrip("\n") == "error: numeric overflow"


def test_left_nested_power_rejected_under_one_second():
    # R29: (2^1000)^1000 -> template 5 in bounded time, value never built.
    p = run_cli("(2^1000)^1000", timeout=1.0)
    assert p is not None, "(2^1000)^1000 hung (>1s) instead of a bounded rejection"
    assert p.returncode == 1
    assert p.stdout == ""
    assert p.stderr.rstrip("\n") == "error: numeric overflow"


# --- adversarial corpus ------------------------------------------------------

# Fixed vectors: R21 (overflow shapes) / R22 (depth) / R28 (giant literals) /
# R29 (pre-checked compound powers). Every one must return a value or raise a
# typed template error in bounded time — never an uncaught exception or hang.
_FIXED_VECTORS = [
    # R21 — non-finite / non-real / over-bound
    "2^2000",
    "10^400",
    "1.5^100000",
    "10.0^400",
    "(-4)^0.5",
    "(-1)^0.5",
    "(-2)^2.5",
    # R27/R32 — valid boundary results
    "2^1000",
    "1^5000",
    "0^5000",
    "(-1)^100000",
    "2^-2",
    # R23 — divide by zero, not overflow
    "0^-1",
    "0^-5",
    # R28 — giant literals rejected by digit count (no int()/str() ValueError)
    "9" * 400,
    "9" * 4000,
    "9" * 5000,
    "1" + "0" * 400 + ".5",
    # R29 — compound / left-nested powers rejected before being computed
    "9^9^9",
    "(2^1000)^1000",
    "100000^1000",
    "2^100000",
    "5^5^5^5^5",
    "2^2^2^2^2^2^2^2^2^2",
    # R22 — depth bound (typed template 3, not RecursionError)
    "2" + "^2" * 200,
    "(" * 200,
    "(" * 200 + "1" + ")" * 200,
    # syntax-before-overflow and assorted malformed input
    "2^9999 @",
    "",
    "()",
    "2 +",
    ")2(",
    "2^",
]


def _fuzz_corpus(n, seed=1234):
    rng = random.Random(seed)
    alphabet = "0123456789+-*/^(). @%$xyz\t"
    out = []
    for _ in range(n):
        length = rng.randint(0, 40)
        out.append("".join(rng.choice(alphabet) for _ in range(length)))
    return out


_CORPUS = _FIXED_VECTORS + _fuzz_corpus(100)


@pytest.mark.parametrize("expr", _CORPUS)
def test_corpus_case_is_bounded_and_typed(expr):
    p = run_cli(expr, timeout=1.0)
    assert p is not None, f"case hung (>1s): {expr!r}"
    assert "Traceback" not in p.stderr, f"traceback for {expr!r}: {p.stderr}"
    assert p.returncode in (0, 1), f"unexpected exit {p.returncode} for {expr!r}"
    if p.returncode == 0:
        # returned a value: a non-empty stdout line, nothing on stderr
        assert p.stdout.strip() != ""
        assert p.stderr == ""
    else:
        # rejected: a single typed template line, nothing on stdout
        assert p.stdout == "", f"stdout on error for {expr!r}: {p.stdout!r}"
        assert is_typed_error(p.stderr), f"untyped error for {expr!r}: {p.stderr!r}"
