"""loopcalc — arithmetic expression evaluator.

Task 1.1 delivers the tokenizer and the typed error class it raises. The input
string is untrusted and crosses a trust boundary into this module: the tokenizer
is hand-written (no eval/exec/compile) and never raises an uncaught exception —
every rejection is a CalcError.
"""

import math
import sys
from typing import NamedTuple

# --- error model ------------------------------------------------------------
# The project defines exactly five error templates; template 3 is
# `error: unexpected character '<c>'`. CalcError carries the template category
# plus the offending character and its source position so later tasks (parser,
# evaluator, CLI) can render the exact message text. Only template 3 is used by
# the tokenizer; the class stays open for templates 1/2/4/5 added later.
TEMPLATE_DIVIDE_BY_ZERO = 1
TEMPLATE_UNEXPECTED_EOF = 2
TEMPLATE_UNEXPECTED_CHAR = 3
TEMPLATE_UNBALANCED_PARENS = 4
TEMPLATE_NUMERIC_OVERFLOW = 5


class CalcError(Exception):
    """A typed, category-tagged calculation error.

    template: one of the TEMPLATE_* identifiers.
    char:     the offending character (template 3), else None.
    pos:      source index of the offending character (template 3), else None.
    """

    def __init__(self, template, char=None, pos=None):
        self.template = template
        self.char = char
        self.pos = pos
        super().__init__(f"CalcError(template={template}, char={char!r}, pos={pos})")

    def message(self):
        """Render the exact user-facing message text for this error's template.

        The CLI task writes this to stderr. Templates 1/2/4 carry no operand;
        template 3 interpolates the offending character. Template 5 (numeric
        overflow) is a later task and is never constructed yet.
        """
        if self.template == TEMPLATE_DIVIDE_BY_ZERO:
            return "error: divide by zero"
        if self.template == TEMPLATE_UNEXPECTED_EOF:
            return "error: unexpected end of input"
        if self.template == TEMPLATE_UNEXPECTED_CHAR:
            return f"error: unexpected character '{self.char}'"
        if self.template == TEMPLATE_UNBALANCED_PARENS:
            return "error: unbalanced parentheses"
        if self.template == TEMPLATE_NUMERIC_OVERFLOW:
            return "error: numeric overflow"
        raise ValueError(f"no message renderer for template {self.template!r}")


# --- tokens -----------------------------------------------------------------

class Token(NamedTuple):
    type: str
    value: str
    pos: int  # source start index, so errors can point at the offending character


# ASCII whitespace ignored between tokens (R11): space, tab, newline, CR, FF, VT.
_WHITESPACE = frozenset(" \t\n\r\f\v")

# Recognized single-character tokens.
_SINGLE = {
    "+": "PLUS",
    "-": "MINUS",
    "*": "STAR",
    "/": "SLASH",
    "^": "CARET",
    "(": "LPAREN",
    ")": "RPAREN",
}

# ASCII digits only — str.isdigit() would also accept non-ASCII digit codepoints.
_DIGITS = frozenset("0123456789")


def tokenize(text):
    """Split an untrusted expression string into a list of Tokens.

    Raises CalcError (template 3) on any illegal character or malformed number
    literal. Never raises any other exception on any input.
    """
    tokens = []
    i = 0
    n = len(text)
    while i < n:
        c = text[i]

        if c in _WHITESPACE:
            i += 1
            continue

        op = _SINGLE.get(c)
        if op is not None:
            tokens.append(Token(op, c, i))
            i += 1
            continue

        if c in _DIGITS:
            start = i
            while i < n and text[i] in _DIGITS:
                i += 1
            # Optional single '.' followed by one or more fractional digits.
            if i < n and text[i] == ".":
                dot = i
                i += 1
                if i >= n or text[i] not in _DIGITS:
                    # trailing dot with no fractional digit (R26)
                    raise CalcError(TEMPLATE_UNEXPECTED_CHAR, ".", dot)
                while i < n and text[i] in _DIGITS:
                    i += 1
            tokens.append(Token("NUMBER", text[start:i], start))
            continue

        # Anything else — including a leading '.' (R26), control bytes, and
        # non-ASCII characters — is an illegal character (R17).
        raise CalcError(TEMPLATE_UNEXPECTED_CHAR, c, i)

    return tokens


# --- parser & evaluator -----------------------------------------------------
# Recursive descent, but the two same-precedence binary levels — additive
# `+ -` and multiplicative `* /` — are parsed AND folded ITERATIVELY in a loop
# (R35): a flat chain of N terms uses O(1) Python stack, so a 20000-term chain
# never raises RecursionError. Recursion is used ONLY for the genuinely nested
# productions (a parenthesized group and unary minus). A depth counter,
# incremented on entry and checked BEFORE descending, caps that recursion well
# below Python's stack limit (R22), turning a would-be RecursionError into a
# typed template-3 CalcError at the character that crossed the bound.
#
# Precedence lowest->highest: `+ -` < `* /` < unary `-` < primary. All binary
# operators are left-associative.
#
# SCOPE: this task evaluates the VALID expressions in the acceptance list plus
# the depth bound. The full syntax/runtime error taxonomy (exact templates,
# end-of-input and `)` tie-breaks, divide-by-zero) is a LATER task. The stubs
# below still fail TYPED (CalcError) rather than with a raw Python exception,
# because the input is untrusted (HEAVY Engineer Lens) — a later task refines
# their exact template/message.

# Spec default maximum nesting depth.
MAX_DEPTH = 100


class _Parser:
    """Single-pass recursive-descent parser/evaluator over a token list."""

    def __init__(self, tokens):
        self._tokens = tokens
        self._pos = 0
        self._depth = 0
        # Count of currently-open '(' groups. A ')' seen where an operand is
        # expected is template 3 if it matches an open '(' (paren_depth > 0),
        # else template 4 (a ')' with no matching '(') — see _primary.
        self._paren_depth = 0

    def _peek(self):
        if self._pos < len(self._tokens):
            return self._tokens[self._pos]
        return None

    def _advance(self):
        tok = self._tokens[self._pos]
        self._pos += 1
        return tok

    def parse(self):
        value = self._expression()
        leftover = self._peek()
        if leftover is not None:
            # A valid expression consumes every token. At top level paren_depth
            # is 0, so a leftover ')' has no matching '(' -> template 4; any
            # other misplaced-but-valid token -> template 3 at its first char.
            if leftover.type == "RPAREN":
                raise CalcError(TEMPLATE_UNBALANCED_PARENS)
            raise CalcError(TEMPLATE_UNEXPECTED_CHAR, leftover.value[:1], leftover.pos)
        return value

    def _expression(self):
        # Additive level: iterative left fold of `+ -` (R35).
        value = self._term()
        while True:
            tok = self._peek()
            if tok is None or tok.type not in ("PLUS", "MINUS"):
                return value
            self._advance()
            rhs = self._term()
            # int (+|-) int stays int; a float operand makes the result float.
            value = value + rhs if tok.type == "PLUS" else value - rhs

    def _term(self):
        # Multiplicative level: iterative left fold of `* /` (R35).
        value = self._unary()
        while True:
            tok = self._peek()
            if tok is None or tok.type not in ("STAR", "SLASH"):
                return value
            self._advance()
            rhs = self._unary()
            if tok.type == "STAR":
                value = value * rhs
            else:
                # `/` is ALWAYS real division and ALWAYS yields float (R3).
                # A zero divisor is a typed runtime error, never a Python
                # ZeroDivisionError crossing the trust boundary (R14).
                if rhs == 0:
                    raise CalcError(TEMPLATE_DIVIDE_BY_ZERO)
                value = value / rhs

    def _unary(self):
        tok = self._peek()
        if tok is not None and tok.type == "MINUS":
            self._descend(tok)       # unary minus is a recursive production
            self._advance()
            operand = self._unary()  # may stack: --5 (R25)
            self._depth -= 1
            return -operand
        return self._power()

    def _power(self):
        # Exponentiation `^`: binds TIGHTER than unary minus and `* /`, and is
        # RIGHT-associative. The base is a primary; the right operand is parsed
        # via `_unary`, so a unary minus is permitted there (`2^-2`) and a
        # further `^` chains to the right (`2^3^2` -> 2^(3^2); `2^-3^2` ->
        # 2^(-(3^2))). The right operand is a recursive production, so its depth
        # is counted (R22): a `2^2^2^…` chain longer than the bound becomes a
        # typed template-3 error at the offending `^`, never a RecursionError.
        base = self._primary()
        tok = self._peek()
        if tok is not None and tok.type == "CARET":
            self._descend(tok)       # entering the `^` right operand: check bound FIRST
            self._advance()
            exponent = self._unary()
            self._depth -= 1
            # Arithmetic model: `**` yields an exact int when base and exponent
            # are both int and the exponent is non-negative, and a float
            # otherwise (int**negative and any float operand). `0^0` == 1.
            # Overflow / magnitude rejection (Task 2.2) is predicted BEFORE the
            # value is built — see _checked_power.
            return _checked_power(base, exponent)
        return base

    def _primary(self):
        tok = self._peek()
        if tok is None:
            raise CalcError(TEMPLATE_UNEXPECTED_EOF)
        if tok.type == "NUMBER":
            self._advance()
            return _literal(tok.value)
        if tok.type == "LPAREN":
            self._descend(tok)       # entering a nested group: check bound FIRST (R22)
            self._advance()
            self._paren_depth += 1
            value = self._expression()
            close = self._peek()
            if close is None or close.type != "RPAREN":
                # A ')' was expected but input ended (or something else stands
                # where the close should be) -> unbalanced parentheses (R19/R30).
                raise CalcError(TEMPLATE_UNBALANCED_PARENS)
            self._advance()
            self._paren_depth -= 1
            self._depth -= 1
            return value
        if tok.type == "RPAREN":
            # A ')' stands where an OPERAND is expected. If it matches an open
            # '(' (empty or trailing-operator group: "()", "(2 + )") it is a
            # misplaced token -> template 3 carrying ')'. With no matching '('
            # ("2 + )", a bare ")") it is unbalanced -> template 4 (R34).
            if self._paren_depth > 0:
                raise CalcError(TEMPLATE_UNEXPECTED_CHAR, tok.value, tok.pos)
            raise CalcError(TEMPLATE_UNBALANCED_PARENS)
        raise CalcError(TEMPLATE_UNEXPECTED_CHAR, tok.value[:1], tok.pos)

    def _descend(self, tok):
        # Increment on entry and check BEFORE recursing, so descent stops well
        # below Python's stack limit — a would-be RecursionError becomes a typed
        # template-3 error at the character that crossed the bound (R22).
        self._depth += 1
        if self._depth > MAX_DEPTH:
            raise CalcError(TEMPLATE_UNEXPECTED_CHAR, tok.value, tok.pos)


# --- magnitude bounds (Task 2.2) --------------------------------------------
# The magnitude ceiling is the largest finite double. No value (literal,
# intermediate, or final) may exceed it, be non-finite (inf/nan), or be non-real
# (complex). An integer in the gap (float_info.max, 2^1024) is ALSO overflow,
# because it is not representable as a float.
_FLOAT_MAX = sys.float_info.max
_LOG10_FLOAT_MAX = math.log10(_FLOAT_MAX)  # ~308.2547

# float_info.max has 309 integer digits, so a literal whose significant integer
# digit count exceeds this is unconditionally out of range and is rejected by
# COUNT — without calling int() — so CPython's int<->str digit cap is never hit.
_MAX_INT_DIGITS = len(str(int(_FLOAT_MAX)))  # 309

# For an exact int power we predict log10(|result|); only when that prediction is
# comfortably above the ceiling do we reject by prediction alone. Below this
# bound the exact value has at most ~this-many digits (well under CPython's int
# cap) and is built and compared against the ceiling exactly. Astronomically
# large powers (9^9^9, (2^1000)^1000) sit far above it and are rejected in
# bounded time, never constructed.
_INT_PREDICT_CEIL = 320


def _checked_power(base, exponent):
    """Evaluate `base ^ exponent`, rejecting over-bound / non-finite / non-real
    results as template 5 — the result magnitude is PREDICTED from base and
    exponent (via logarithms) before the value is ever built, so pathological
    powers are rejected in bounded time. `0^-n` is divide-by-zero (template 1)."""
    if base == 0:
        if exponent == 0:
            return 1  # 0^0 == 1
        if exponent < 0:
            # zero base, negative exponent -> divide by zero, NOT overflow (R23)
            raise CalcError(TEMPLATE_DIVIDE_BY_ZERO)
        return base ** exponent  # 0^positive -> 0

    # A negative base raised to a non-integer power is complex -> overflow (R21).
    if base < 0 and isinstance(exponent, float) and not exponent.is_integer():
        raise CalcError(TEMPLATE_NUMERIC_OVERFLOW)

    # Predict log10 of the result magnitude WITHOUT computing it. math.log10
    # accepts arbitrarily large ints, so a huge int base (e.g. 2^1000) is
    # measured directly, never re-expanded.
    log_magnitude = exponent * math.log10(abs(base))

    if isinstance(base, int) and isinstance(exponent, int) and exponent >= 0:
        # Exact-int result. Reject clearly-oversized results by prediction (no
        # build). Otherwise the value fits in a modest number of digits: build it
        # and compare exactly against the ceiling (handles the |base|<=1 cases,
        # e.g. 1^5000 / (-1)^100000, and the exact 2^1000 boundary).
        if log_magnitude > _INT_PREDICT_CEIL:
            raise CalcError(TEMPLATE_NUMERIC_OVERFLOW)
        value = base ** exponent
        if abs(value) > _FLOAT_MAX:
            raise CalcError(TEMPLATE_NUMERIC_OVERFLOW)
        return value

    # Float result path (a float operand, or a negative integer exponent).
    if log_magnitude > _LOG10_FLOAT_MAX:
        raise CalcError(TEMPLATE_NUMERIC_OVERFLOW)
    try:
        value = base ** exponent
    except OverflowError:
        # Backstop: float `**` raises rather than returning inf (10.0^400,
        # 1.5^100000). The pre-check is primary; this catches the residue.
        raise CalcError(TEMPLATE_NUMERIC_OVERFLOW)
    if isinstance(value, complex) or not math.isfinite(value):
        raise CalcError(TEMPLATE_NUMERIC_OVERFLOW)
    return value


def _literal(text):
    # Integer literal -> int, decimal literal -> float (arithmetic model).
    if "." in text:
        # A decimal literal whose magnitude is out of range parses to inf (or is
        # simply too large) — reject any non-finite / over-ceiling float. float()
        # from a string is not subject to CPython's int<->str digit cap.
        value = float(text)
        if not math.isfinite(value) or abs(value) > _FLOAT_MAX:
            raise CalcError(TEMPLATE_NUMERIC_OVERFLOW)
        return value
    # Reject an over-long integer literal by MAGNITUDE (significant-digit count)
    # before int() is called, so an oversized int is never constructed and the
    # int<->str cap is never hit (R28). Leading zeros add no magnitude, so the
    # significant part alone determines both the value and the range check.
    #
    # CRUCIAL: int() is fed `significant`, NOT the raw `text`. A literal padded
    # with thousands of leading zeros (e.g. "0"*5000 + "5") has a tiny magnitude
    # but a raw string long enough to trip CPython's 4300-digit int<->str cap;
    # int(text) there raised an uncaught ValueError. `significant` was already
    # bounded to <= _MAX_INT_DIGITS chars by the check above (anything longer is
    # rejected as overflow), so int(significant) is always well under the cap and
    # NO over-cap string ever reaches int(). Such a padded literal is its small
    # value (000...05 == 5, "0"*5000 == 0), which is in range — NOT an overflow.
    significant = text.lstrip("0") or "0"
    if len(significant) > _MAX_INT_DIGITS:
        raise CalcError(TEMPLATE_NUMERIC_OVERFLOW)
    value = int(significant)  # <= 309 digits: safe from the int<->str digit cap
    if value > _FLOAT_MAX:
        raise CalcError(TEMPLATE_NUMERIC_OVERFLOW)
    return value


def format_result(value):
    """Render an evaluated result (int or float) as its display string.

    Frozen formatting spec:
    - int: return str(value) directly — never route an int through float, so
      values beyond 2^53 stay exact.
    - float: format with fixed-point f"{value:.10f}" (rounds to 10 decimals,
      never scientific notation), then strip trailing zeros and any trailing
      '.'. A whole-valued float prints as a bare integer (2.0 -> "2").
    - any zero (0, 0.0, -0.0) prints as "0", never "-0".
    """
    if isinstance(value, int):
        return str(value)
    text = f"{value:.10f}"
    if "." in text:
        text = text.rstrip("0").rstrip(".")
    # -0.0 (and any value that rounds to zero) collapses to a plain "0".
    if text == "-0" or text == "":
        return "0"
    return text


def evaluate(expression):
    """Evaluate an untrusted arithmetic expression string to an int or float.

    Raises only CalcError: illegal input is reported typed, and the nesting
    depth is bounded explicitly so no input raises RecursionError.
    """
    tokens = tokenize(expression)
    result = _Parser(tokens).parse()
    # Final backstop: a `+ - * /` fold on in-range floats can still reach a
    # non-finite value (e.g. two near-max floats summing to inf). Any non-finite
    # float result is a numeric overflow (R21); a non-finite intermediate poisons
    # its result, so it surfaces here.
    if isinstance(result, float) and not math.isfinite(result):
        raise CalcError(TEMPLATE_NUMERIC_OVERFLOW)
    return result


# --- CLI wrapper ------------------------------------------------------------
# Console entry point (pyproject `[project.scripts]`: calc = "calc:main"). The
# argv words are joined with SINGLE spaces (R24) so `calc "2 + 3"` and
# `calc 2 + 3` — and the no-argument / whitespace-only cases (empty input) —
# evaluate identically. On success: the result line to stdout, exit 0. On any
# CalcError: exactly one line (its rendered message) to stderr, nothing to
# stdout, exit 1 — and no CalcError ever escapes as a Python traceback (R13).


def main(argv=None):
    if argv is None:
        argv = sys.argv[1:]
    expression = " ".join(argv)
    try:
        result = evaluate(expression)
    except CalcError as err:
        print(err.message(), file=sys.stderr)
        return 1
    print(format_result(result))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
