"""Task 2.1 — exponentiation operator `^`.

Covers R5, R6, R7, R8, R22, R31: `^` supported, right-associative, binds tighter
than unary minus, unary minus permitted as an exponent operand, right-assoc with a
unary-minus exponent operand, `^` binds tighter than `*`, and a `^`-chain deeper
than the depth bound raises a typed template-3 error with no RecursionError.

SCOPE: in-range operands only. Numeric overflow / magnitude rejection (template 5)
is Task 2.2 and is deliberately NOT tested here.
"""

import pytest

from calc import (
    CalcError,
    TEMPLATE_UNEXPECTED_CHAR,
    evaluate,
)


def test_basic_power():
    # R5
    assert evaluate("2 ^ 10") == 1024


def test_power_is_right_associative():
    # R6: 2^(3^2) = 2^9 = 512, not (2^3)^2 = 64.
    assert evaluate("2^3^2") == 512


def test_power_binds_tighter_than_unary_minus():
    # R7: -2^2 parses as -(2^2) = -4, not (-2)^2 = 4.
    assert evaluate("-2^2") == -4


def test_unary_minus_permitted_as_exponent_operand():
    # R8
    assert evaluate("2^-2") == 0.25


def test_right_assoc_with_unary_minus_exponent_operand():
    # R31: 2^(-(3^2)) = 2^-9 = 0.001953125.
    assert evaluate("2^-3^2") == 0.001953125


def test_power_binds_tighter_than_star():
    # 2 * (3^2) = 18, not (2*3)^2 = 36.
    assert evaluate("2 * 3 ^ 2") == 18


def test_exact_power_stays_int():
    result = evaluate("2 ^ 10")
    assert result == 1024
    assert isinstance(result, int)


def test_negative_exponent_yields_float():
    result = evaluate("2^-2")
    assert result == 0.25
    assert isinstance(result, float)


def test_zero_to_the_zero_is_one():
    assert evaluate("0 ^ 0") == 1


def test_power_binds_tighter_than_addition():
    assert evaluate("1 + 2 ^ 3") == 9


def test_deep_power_chain_raises_typed_template3_no_recursion_error():
    # A "2^2^2^...^2" chain longer than the depth bound must raise a typed
    # template-3 error at the offending character, never a RecursionError.
    expr = "2" + "^2" * 200
    with pytest.raises(CalcError) as excinfo:
        evaluate(expr)
    err = excinfo.value
    assert err.template == TEMPLATE_UNEXPECTED_CHAR
    # The offending character is the '^' whose right operand crossed the depth
    # bound — a typed error, never a Python RecursionError.
    assert err.char == "^"
