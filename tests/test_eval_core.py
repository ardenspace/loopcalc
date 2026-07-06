"""Task 1.2 — parser & evaluator core over VALID expressions.

Covers the acceptance list: precedence, parentheses, real division,
left-associativity, unary minus (leading and stacked), iterative flat chains
(R35), the depth bound (R22), and the no-eval source guarantee (R12).
"""

import pathlib

import pytest

from calc import (
    CalcError,
    TEMPLATE_UNEXPECTED_CHAR,
    evaluate,
)


def test_multiplication_binds_tighter():
    assert evaluate("2 + 3 * 4") == 14


def test_parentheses_override_precedence():
    assert evaluate("(2 + 3) * 4") == 20


def test_division_is_real():
    assert evaluate("10 / 4") == 2.5


def test_division_always_yields_float():
    result = evaluate("4 / 2")
    assert result == 2.0
    assert isinstance(result, float)


def test_subtraction_is_left_associative():
    assert evaluate("10 - 2 - 3") == 5


def test_unary_minus_on_leading_operand():
    assert evaluate("-5 + 3") == -2


def test_stacked_unary_minus():
    assert evaluate("--5") == 5


def test_integer_arithmetic_stays_int():
    assert isinstance(evaluate("2 + 3 * 4"), int)


def test_decimal_literal_is_float():
    assert isinstance(evaluate("1.5 + 1"), float)
    assert evaluate("1.5 + 1") == 2.5


def test_flat_chain_evaluates_iteratively_without_recursion_error():
    # 20000 "+1" terms after a leading 1 -> sum 20001. Both parse and eval must
    # be iterative or this raises RecursionError.
    expr = "1" + "+1" * 20000
    assert evaluate(expr) == 20001


def test_deep_nesting_raises_typed_template3_at_offending_paren():
    expr = "(" * 200
    with pytest.raises(CalcError) as excinfo:
        evaluate(expr)
    err = excinfo.value
    assert err.template == TEMPLATE_UNEXPECTED_CHAR
    assert err.char == "("
    # The '(' that crossed the depth-100 bound is the 101st, at index 100.
    assert err.pos == 100


def test_source_contains_no_eval_family_call():
    src = pathlib.Path(__file__).resolve().parent.parent / "calc.py"
    text = src.read_text()
    for forbidden in ("eval(", "exec(", "compile("):
        assert forbidden not in text, f"calc.py must not call {forbidden}"
