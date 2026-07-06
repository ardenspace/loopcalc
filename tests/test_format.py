"""Tests for calc.format_result — turning an evaluated int|float into its
display string (frozen formatting spec)."""

from calc import format_result


def test_int_uses_str():
    assert format_result(14) == "14"


def test_large_int_stays_exact():
    # never routed through float — exact beyond 2^53
    assert format_result(2**60) == str(2**60)


def test_whole_float_has_no_decimal_point():
    assert format_result(2.0) == "2"


def test_simple_fractions():
    assert format_result(2.5) == "2.5"
    assert format_result(1 / 8) == "0.125"


def test_rounds_to_ten_decimals():
    assert format_result(10 / 3) == "3.3333333333"


def test_binary_float_noise_collapses():
    assert format_result(0.1 + 0.2) == "0.3"


def test_small_value_is_plain_decimal_not_scientific():
    assert format_result(1 / 100000) == "0.00001"
    assert format_result(-1 / 100000) == "-0.00001"


def test_zeros_never_negative():
    assert format_result(0) == "0"
    assert format_result(0.0) == "0"
    assert format_result(-0.0) == "0"
