"""Task 1.3 — syntax & runtime error taxonomy (templates 1-4 + tie-breaks).

Every input here is malformed and must resolve to exactly ONE CalcError of the
correct template, with the exact spec message text. No input may raise an
uncaught (non-CalcError) exception.
"""

import pytest

from calc import (
    CalcError,
    evaluate,
    TEMPLATE_DIVIDE_BY_ZERO,
    TEMPLATE_UNEXPECTED_EOF,
    TEMPLATE_UNEXPECTED_CHAR,
    TEMPLATE_UNBALANCED_PARENS,
)


def _err(expr):
    with pytest.raises(CalcError) as excinfo:
        evaluate(expr)
    return excinfo.value


# --- template 1: divide by zero (R14) --------------------------------------

def test_divide_by_zero_is_template1():
    e = _err("1 / 0")
    assert e.template == TEMPLATE_DIVIDE_BY_ZERO
    assert e.message() == "error: divide by zero"


# --- template 2: unexpected end of input (R15, R16) ------------------------

def test_trailing_operator_is_template2():
    e = _err("2 +")
    assert e.template == TEMPLATE_UNEXPECTED_EOF
    assert e.message() == "error: unexpected end of input"


def test_empty_string_is_template2():
    assert _err("").template == TEMPLATE_UNEXPECTED_EOF


def test_whitespace_only_is_template2():
    assert _err("   ").template == TEMPLATE_UNEXPECTED_EOF


# --- template 3: misplaced-but-valid token (R18) ---------------------------

def test_two_numbers_is_template3_carrying_3():
    e = _err("2 3")
    assert e.template == TEMPLATE_UNEXPECTED_CHAR
    assert e.char == "3"
    assert e.message() == "error: unexpected character '3'"


def test_leading_star_is_template3_carrying_star():
    e = _err("* 3")
    assert e.template == TEMPLATE_UNEXPECTED_CHAR
    assert e.char == "*"
    assert e.message() == "error: unexpected character '*'"


# --- template 4: unbalanced parentheses (R19) ------------------------------

def test_unclosed_paren_is_template4():
    e = _err("(2 + 3")
    assert e.template == TEMPLATE_UNBALANCED_PARENS
    assert e.message() == "error: unbalanced parentheses"


def test_extra_close_paren_is_template4():
    assert _err("2 + 3)").template == TEMPLATE_UNBALANCED_PARENS


# --- tie-breaks (R30, R34) -------------------------------------------------

def test_open_then_trailing_operator_is_template2_not_paren():
    # "(2 +": an OPERAND is expected after '+', so EOF -> template 2.
    assert _err("(2 +").template == TEMPLATE_UNEXPECTED_EOF


def test_open_with_operand_unclosed_is_template4():
    # "(2 + 3": a ')' is expected at EOF -> template 4.
    assert _err("(2 + 3").template == TEMPLATE_UNBALANCED_PARENS


def test_empty_group_is_template3_close_paren():
    e = _err("()")
    assert e.template == TEMPLATE_UNEXPECTED_CHAR
    assert e.char == ")"
    assert e.message() == "error: unexpected character ')'"


def test_trailing_operator_group_is_template3_close_paren():
    e = _err("(2 + )")
    assert e.template == TEMPLATE_UNEXPECTED_CHAR
    assert e.char == ")"


def test_whitespace_group_is_template3_close_paren():
    e = _err("( )")
    assert e.template == TEMPLATE_UNEXPECTED_CHAR
    assert e.char == ")"


def test_close_paren_no_match_is_template4():
    # "2 + )": a ')' with no matching '(' -> template 4.
    assert _err("2 + )").template == TEMPLATE_UNBALANCED_PARENS
