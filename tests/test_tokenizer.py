"""Tokenizer tests — Task 1.1 (covers R11, R17, R26)."""

import pytest

from calc import CalcError, Token, tokenize, TEMPLATE_UNEXPECTED_CHAR


def types(toks):
    return [t.type for t in toks]


def values(toks):
    return [t.value for t in toks]


def positions(toks):
    return [t.pos for t in toks]


# --- basic tokenization -----------------------------------------------------

def test_simple_addition_ignores_spaces():
    toks = tokenize("2 + 3")
    assert types(toks) == ["NUMBER", "PLUS", "NUMBER"]
    assert values(toks) == ["2", "+", "3"]


def test_tokens_carry_source_position():
    toks = tokenize("2 + 3")
    # '2' at 0, '+' at 2, '3' at 4
    assert positions(toks) == [0, 2, 4]


# --- R11: whitespace between tokens -----------------------------------------

def test_tab_between_tokens_equivalent_to_no_space():
    # Same token stream (kind + value); source positions legitimately shift by
    # the width of the ignored whitespace.
    with_tab = tokenize("2+\t3")
    without = tokenize("2+3")
    assert types(with_tab) == types(without)
    assert values(with_tab) == values(without)


def test_all_whitespace_kinds_ignored():
    # space, tab, newline, carriage return, form feed, vertical tab
    spaced = "2 \t\n\r\x0c\x0b+ 3"
    toks = tokenize(spaced)
    assert types(toks) == ["NUMBER", "PLUS", "NUMBER"]
    assert values(toks) == ["2", "+", "3"]


def test_empty_and_whitespace_only_yield_no_tokens():
    assert tokenize("") == []
    assert tokenize(" \t\n\r\x0c\x0b") == []


# --- number literals --------------------------------------------------------

def test_decimal_is_single_number_token():
    toks = tokenize("10.5")
    assert types(toks) == ["NUMBER"]
    assert values(toks) == ["10.5"]
    assert positions(toks) == [0]


# --- ^ ( ) recognition ------------------------------------------------------

def test_caret_and_parens_recognized():
    toks = tokenize("(2)^3")
    assert types(toks) == ["LPAREN", "NUMBER", "RPAREN", "CARET", "NUMBER"]
    assert values(toks) == ["(", "2", ")", "^", "3"]


def test_all_operators_recognized():
    toks = tokenize("+-*/^()")
    assert types(toks) == [
        "PLUS", "MINUS", "STAR", "SLASH", "CARET", "LPAREN", "RPAREN",
    ]


# --- R17: illegal character -> template 3 -----------------------------------

def test_illegal_character_raises_template3():
    with pytest.raises(CalcError) as exc:
        tokenize("2 @ 3")
    err = exc.value
    assert err.template == TEMPLATE_UNEXPECTED_CHAR == 3
    assert err.char == "@"
    assert err.pos == 2


# --- R26: malformed number literals -----------------------------------------

def test_leading_dot_raises_template3_at_dot():
    with pytest.raises(CalcError) as exc:
        tokenize(".5")
    err = exc.value
    assert err.template == 3
    assert err.char == "."
    assert err.pos == 0


def test_trailing_dot_raises_template3_at_dot():
    with pytest.raises(CalcError) as exc:
        tokenize("5.")
    err = exc.value
    assert err.template == 3
    assert err.char == "."
    assert err.pos == 1


def test_trailing_dot_followed_by_non_digit():
    with pytest.raises(CalcError) as exc:
        tokenize("5.+3")
    err = exc.value
    assert err.template == 3
    assert err.char == "."
    assert err.pos == 1


# --- security: no input byte ever raises an uncaught exception ---------------

def test_control_byte_is_typed_error_not_crash():
    with pytest.raises(CalcError) as exc:
        tokenize("\x07")
    assert exc.value.char == "\x07"
    assert exc.value.pos == 0


def test_non_ascii_char_is_typed_error():
    with pytest.raises(CalcError) as exc:
        tokenize("é")
    assert exc.value.char == "é"
    assert exc.value.template == 3


def test_non_ascii_digits_are_rejected_not_accepted():
    # str.isdigit() is True for these, but the grammar is ASCII 0-9 only.
    for ch in ["²", "٥", "５"]:  # superscript 2, Arabic 5, fullwidth 5
        with pytest.raises(CalcError) as exc:
            tokenize(ch)
        assert exc.value.char == ch
        assert exc.value.template == 3


def test_fuzz_every_rejection_is_typed_error():
    # No byte/codepoint may produce an uncaught exception; every rejection is CalcError.
    for cp in list(range(0, 0x110, 1)) + [0x2028, 0x3000, 0x1F600]:
        s = chr(cp)
        try:
            tokenize(s)
        except CalcError:
            pass  # acceptable typed rejection
        # any other exception propagates and fails the test
