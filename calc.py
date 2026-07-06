"""loopcalc — arithmetic expression evaluator.

Task 1.1 delivers the tokenizer and the typed error class it raises. The input
string is untrusted and crosses a trust boundary into this module: the tokenizer
is hand-written (no eval/exec/compile) and never raises an uncaught exception —
every rejection is a CalcError.
"""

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
