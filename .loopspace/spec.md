# Spec: loopcalc — arithmetic expression evaluator CLI
version: 1
status: approved

## Overview
A command-line calculator that evaluates a single arithmetic expression string and
prints the result. It uses a real tokenizer → parser → evaluator pipeline — never
Python's `eval()`. Every malformed, extreme, or untrusted input must degrade to a clean,
exact error message on stderr with exit code 1 — never a crash, traceback, hang, or
resource-exhaustion. This is a loopspace end-to-end dogfood target: pure logic, zero
runtime dependencies, no I/O beyond argv/stdout/stderr.

## Goals
- Evaluate expressions over `+ - * / ^`, parentheses, unary minus, and integer/decimal
  literals with correct operator precedence and associativity.
- Print results in a clean, deterministic, testable format (integer when whole, else a
  rounded/trimmed decimal).
- Reject every malformed or extreme input with an exact, category-specific error message
  on stderr and exit code 1, without ever crashing, hanging, or invoking `eval()`.
- Be fully unit-testable via pytest by importing the evaluator from a top-level module.

## Non-Goals
- No variables, no named functions, no REPL/interactive mode, no config files.
- No modulo, no comparison/boolean operators, no bitwise operators.
- No scientific-notation literals (e.g. `1e9`), no hex/binary/octal literals.
- No complex-number results: a computation that would be non-real is an error, not a
  result.
- No arbitrary-precision or big-number support beyond IEEE-754 double range: any value
  outside that range is a numeric-overflow error, not a result (see Bounds).
- No arbitrary-precision decimal arithmetic — integer arithmetic is exact within range
  (Python `int`), fractional/division results use IEEE-754 `float`; output formatting
  hides float noise (see User Lens).
- No output formatting beyond the integer/rounded-decimal rule specified below.
- No input source other than the command-line argument(s).

## Company Lens
- Timeline: no deadline. Pure loopspace E2E dogfood; nobody downstream is blocked. The
  spec explicitly prioritizes correctness over speed.
- Cost bounds: zero runtime dependencies, zero infra, zero API/token cost. Pure local
  Python logic. The only tooling is pytest (dev-only, already scaffolded).
- MVP (smallest shippable version): a `calc`-style CLI that evaluates expressions using
  `+ - * / ^`, parentheses, unary minus, integer and decimal literals, and arbitrary
  whitespace — printing the correct result or a clean error. The bounded-domain error
  handling (overflow class, depth/magnitude bounds) is in-scope, not gold-plating:
  "hostile input never crashes or hangs" is the core promise of this dogfood, so it is
  part of the MVP, not a v2 add.

## User Lens
- Who: a developer (and the loopspace pipeline itself) invoking the tool as
  `calc "2 + 3 * 4"` and reading a single result line on stdout, or a single error line
  on stderr. There is no interactive session.
- The moment that must feel effortless: type an expression, get the mathematically
  correct answer with correct precedence, and output that reads the way a person would
  write the number (no spurious `.0`, no floating-point noise). ("Effortless" and "no
  surprises" are pinned entirely by the exact number-format rules R9/R10 and the five
  error templates below — test against those, not the adjectives.)
- Number output format (must be exact for tests):
  - An exact `int` result is printed with `str()` directly — never routed through `float`
    — so exactness is preserved for large integers beyond `2^53`
    (e.g. `2+3*4` → `14`, `2^10` → `1024`, `2^1000` → its exact 302-digit value).
  - A `float` result is formatted as fixed-point with `f"{value:.10f}"` (which rounds to
    10 decimal places and never uses scientific notation), then trailing zeros and any
    trailing `.` are stripped. A whole-valued float thus prints with no decimal point
    (`4/2` → `2`); a fractional one keeps its digits (`10/4` → `2.5`, `1/8` → `0.125`,
    `10/3` → `3.3333333333`, `0.1+0.2` → `0.3`); a small-magnitude one stays plain decimal
    (`1/100000` → `0.00001`, not `1e-05`).
  - Any zero result — `int` `0`, `0.0`, or a value that rounds to zero — prints as `0`,
    never `-0` or `-0.0`.
- What would make a user abandon it: a crash/traceback on bad input, a hang on hostile
  input, wrong precedence, or ugly output like `0.30000000000000004`. The spec forecloses
  all of these.

## Engineer Lens
- Security (top priority):
  - The command-line expression string is untrusted input crossing a trust boundary into
    the tokenizer/parser. It must be evaluated by a hand-written tokenizer → parser →
    evaluator only. `eval()`, `exec()`, `compile()`, and any dynamic-execution path are
    forbidden — a hard requirement, not a preference.
  - No secrets, credentials, or PII are handled. No filesystem or network I/O. The only
    outputs are stdout (result) and stderr (error).
  - Malformed, adversarial, or pathological input must never crash, raise an uncaught
    exception, print a traceback, hang, or exhaust memory/stack. It must always resolve
    to a specified error path. Two abuse vectors are structurally bounded (see Bounds):
    deep recursion (stack) and oversized numbers (CPU/memory/str-digit limits).
- Arithmetic model:
  - Integer literals evaluate to Python `int`; decimal literals evaluate to `float`.
  - `+ - *` yield `int` when both operands are `int`, else `float`. `/` is always real
    division and always yields `float` (`10/4` → `2.5`, `4/2` → `2.0` printed as `2`).
  - `^` yields an exact `int` when base and exponent are both `int` and the exponent is
    non-negative; otherwise it is computed as a `float` power. `0^0` = `1`.
  - Any value — literal, intermediate, or final — is valid only if it is a finite real
    number representable as an IEEE-754 double, i.e. magnitude ≤ `sys.float_info.max`
    (`≈ 1.7976931348623157e308`, the largest finite double). A value that is non-finite
    (`inf`/`nan`), non-real (`complex`, e.g. a negative base to a fractional power such as
    `(-4)^0.5`), or of magnitude exceeding `sys.float_info.max` is a numeric-overflow
    error (template 5), never a printed result. Note the ceiling is the largest finite
    double, not `2^1024`: an integer in the gap `(float_info.max, 2^1024)` is also
    overflow, because converting it to `float` (e.g. via `/` or a float operand) is not
    representable.
  - Backstop: any `OverflowError` raised during evaluation — Python's `float` `**` raises
    it rather than returning `inf` (e.g. `10.0^400`, `1.5^100000`), and `float(bigint)`
    raises it for an out-of-range `int` — is caught and mapped to template 5, so no
    overflow path can ever escape as an uncaught exception.
- Bounds (structural, so pathological input can never crash or hang; concrete values are
  the spec's chosen defaults):
  - Magnitude bound: no value may exceed `sys.float_info.max` in magnitude. For `^`,
    whether the result exceeds the bound is determined *before* computing it (from the
    base and exponent, so e.g. `9^9^9`, `2^100000`, `(2^1000)^1000`, and `100000^1000`
    are rejected in bounded time without ever constructing the oversized value). A numeric
    literal whose integer-part digit count implies an out-of-range magnitude is likewise
    rejected by digit count, without constructing an oversized `int` (so CPython's
    4300-digit int↔str limit is never reached). All admitted values print safely.
  - Depth bound: a fixed maximum recursion depth (spec default: 100), enforced by an
    explicit depth counter incremented on entry to each recursive production —
    parenthesized group, unary minus, and the right operand of `^` — and checked *before*
    descending. Input exceeding it is rejected via template 3 at the offending character.
    Because the counter stops descent well below the interpreter's stack limit, and
    covers `^` chains (`2^2^2^…`) as well as parens/unary, `RecursionError` can never
    surface for any argv-sized input.
  - Flat chains are iterative: same-precedence binary sequences (`+ -` and `* /`) are
    both parsed and evaluated iteratively (a left fold in a loop), not by recursion, so a
    flat chain of any argv-length (`1+1+1+…`) adds zero recursion depth and can never
    raise `RecursionError`. Only parentheses, unary minus, and `^` right operands consume
    the depth counter above.
- Error contract (exact, machine-checkable):
  - On any error: write exactly one line to **stderr**, write **nothing to stdout**, and
    exit with code **1**. A successful evaluation writes the result line to stdout and
    exits **0**.
  - There are exactly five error message templates:
    1. `error: divide by zero` — any division by zero during evaluation: a `/` with a
       zero divisor, and a zero base raised to a negative power (`0^-1`).
    2. `error: unexpected end of input` — the expression ends while an operand is
       expected (e.g. `2 +`, `2 ^`, `(2 +`), or the input is empty / whitespace-only /
       absent.
    3. `error: unexpected character '<c>'` — where `<c>` is the offending character,
       printed as-is. Used for illegal characters (`2 @ 3` → `'@'`), for a valid token in
       an invalid position pointing at that token's first character (`2 3` → `'3'`,
       `(2+3)5` → `'5'`, `* 3` → `'*'`), for a malformed number literal (`.5` and `5.` →
       `'.'`), and for input exceeding the max depth (the `(`, `-`, or `^`-operand
       character that crossed the bound).
    4. `error: unbalanced parentheses` — a `(` never closed (a `)` was expected but input
       ended, e.g. `(2 + 3`), or a `)` that has no matching `(` (e.g. `2 + 3)`, `2 + )`).
    5. `error: numeric overflow` — a value that is non-finite, non-real, or exceeds
       `sys.float_info.max` in magnitude (per the magnitude bound above).
  - Error precedence / tie-breaks:
    - The parser scans left to right and reports the error at the first position that
      fails.
    - End of input where more is required: an expected **operand** yields template 2, an
      expected **closing `)`** yields template 4 (so `(2 +` → template 2, `(2 + 3` →
      template 4).
    - A `)` token specifically: if it has **no matching open `(`**, it is template 4
      (`2 + 3)`, `2 + )`, a bare `)`); if it **matches an open `(`** but appears where an
      operand is expected (an empty or trailing-operator group, `()`, `(2 + )`,
      `( )`), it is template 3 (`error: unexpected character ')'`).
    - Parsing completes before evaluation, so any template 2/3/4 (syntax) error is always
      reported before any template 5 (overflow) error, regardless of position
      (`2^9999 @` → template 3 at `@`, never overflow).
    - No misplaced-but-valid token gets its own message — such tokens reuse template 3.
      No sixth message class exists.
- Operator semantics:
  - Precedence (lowest → highest): `+ -` (binary) < `* /` < unary `-` < `^`.
  - `+ - * /` are left-associative. `/` is real division (`10 / 4` → `2.5`).
  - `^` is right-associative and binds tighter than unary minus: `2^3^2` → `512`,
    `-2^2` → `-4`, `2^-2` → `0.25`, `2^-3^2` → `2^(-(3^2))` = `2^-9` = `0.001953125`.
  - Unary minus may appear before a factor or an exponent's operand, and may stack
    (`--5` → `5`).
  - Because the magnitude bound is on the result, not the exponent, mathematically small
    powers with large exponents are valid: `1^5000` → `1`, `0^5000` → `0`,
    `(-1)^100000` → `1`.
  - Literals are non-negative numbers: one or more integer digits, optionally followed by
    a `.` and one or more fractional digits. A leading `.` (`.5`) or a trailing `.`
    (`5.`) is invalid (template 3 at the `.`). A leading `-` is always the unary-minus
    operator, never part of the literal.
  - Whitespace between tokens is ignored; "whitespace" means ASCII space, tab, newline,
    carriage return, form feed, and vertical tab. Any other non-token character is a
    template-3 error.
- Input source & entry point: the expression is the command-line argument(s) joined with
  single spaces, so both `calc "2 + 3"` and `calc 2 + 3` evaluate the same expression. No
  arguments, or arguments that are empty/whitespace-only, is treated as empty input →
  template 2. The tool is exposed as a `calc` console entry point (pyproject
  `[project.scripts]`, `calc = "calc:main"`); its evaluator also lives in a top-level
  `calc.py` importable directly by tests.
- Over-engineering boundaries (keep simple in v1): plain Python `int`/`float` arithmetic
  — no `Decimal`, no `fractions`. One tokenizer pass, one recursive-descent parser, one
  evaluation pass. No plugin system, no operator registry, no configurability.
- Testing strategy: pytest (`python3 -m pytest`), already scaffolded with
  `pythonpath = ["."]` so a top-level `calc.py` imports directly into `tests/`. The
  evaluator must be reachable as an importable function (input string → numeric value, or
  a raised catchable domain error carrying its template category) so individual behaviors
  are unit-tested without spawning a subprocess; the CLI wrapper (argv → stdout/stderr/
  exit code) is tested separately. Highest-confidence tests: (a) the seed's example table
  end-to-end; (b) a fixed adversarial corpus — the R21/R22/R28/R29 vectors plus random
  fuzz inputs — each of which must exit 0 or 1 with no traceback on stderr, run under a
  short per-case timeout to catch hangs. Platform: Python ≥ 3.10 (per `pyproject.toml`),
  no OS-specific behavior.

## Designer Lens
Not applicable: no UI surface (non-interactive CLI; output is a single plain-text line
on stdout or stderr).

## Requirements
- R1: `2 + 3 * 4` evaluates to `14` (multiplication binds tighter than addition).
- R2: `(2 + 3) * 4` evaluates to `20` (parentheses override precedence).
- R3: `10 / 4` evaluates to `2.5` (real division, not integer division).
- R4: `-5 + 3` evaluates to `-2` (unary minus on a leading operand).
- R5: `2 ^ 10` evaluates to `1024` (exponentiation supported).
- R6: `2^3^2` evaluates to `512` (`^` is right-associative).
- R7: `-2^2` evaluates to `-4` (`^` binds tighter than unary minus).
- R8: `2^-2` evaluates to `0.25` (unary minus permitted as an exponent operand).
- R9: A whole-valued result prints as an integer with no decimal point, including whole
  values produced by `/` or `^` (e.g. `4/2` → `2`, `2^10` → `1024`); an exact `int`
  result is printed via `str()` without float conversion so it stays exact beyond `2^53`;
  any zero result prints as `0`, never `-0`.
- R10: A non-whole `float` result is formatted with `f"{value:.10f}"` (fixed-point,
  10-decimal rounding, never scientific notation) then trailing zeros and any trailing `.`
  are stripped (e.g. `10/3` → `3.3333333333`, `0.1+0.2` → `0.3`, `1/8` → `0.125`).
- R11: Arbitrary whitespace (ASCII space, tab, newline, CR, FF, VT) between tokens is
  ignored (e.g. `  2+\t 3 ` → `5`).
- R12: The evaluator never calls `eval()`, `exec()`, `compile()`, or any dynamic-code
  path; evaluation is done by a hand-written tokenizer → parser → evaluator.
- R13: On any error, the program writes exactly one line to stderr, writes nothing to
  stdout, and exits with code 1; a successful run writes the result to stdout and exits 0.
- R14: `1 / 0` prints `error: divide by zero` to stderr and exits 1.
- R15: `2 +` prints `error: unexpected end of input` to stderr and exits 1.
- R16: Empty, whitespace-only, or absent input prints `error: unexpected end of input` to
  stderr and exits 1.
- R17: `2 @ 3` prints `error: unexpected character '@'` to stderr and exits 1 (illegal
  character).
- R18: A valid token in an invalid position prints `error: unexpected character '<c>'`
  pointing at that token's first character and exits 1 (e.g. `2 3` → `'3'`,
  `(2+3)5` → `'5'`, `* 3` → `'*'`).
- R19: `(2 + 3` prints `error: unbalanced parentheses` (a `)` was expected) and exits 1;
  a stray `)` (e.g. `2 + 3)`) prints `error: unbalanced parentheses` and exits 1.
- R20: No malformed, adversarial, or pathological input ever produces a crash, an uncaught
  exception, a Python traceback, a hang, or memory/stack exhaustion — every rejection
  goes through R13's path using one of the five templates.
- R21: Any computation yielding a non-finite (`inf`/`nan`), non-real (`complex`,
  e.g. `(-4)^0.5`), or over-`float_info.max` value prints `error: numeric overflow` and
  exits 1 — for integer `^` (e.g. `2^2000`), for float `^` that raises `OverflowError`
  (e.g. `10.0^400`, `1.5^100000`), and for an in-gap integer forced to float (e.g.
  `10^400 / 2`).
- R22: Input nested deeper than the max depth (e.g. 101+ leading `(`, `-`, or a
  `2^2^2^…` chain longer than the bound) prints `error: unexpected character '<c>'` at the
  character that crossed the bound, exits 1, and never raises `RecursionError`.
- R23: `0^-1` (zero base, negative exponent) prints `error: divide by zero` and exits 1.
- R24: The expression is the argv tokens joined with single spaces, so `calc 2 + 3` and
  `calc "2 + 3"` both evaluate to `5`.
- R25: Stacked unary minus is valid: `--5` evaluates to `5`.
- R26: A malformed number literal prints `error: unexpected character '.'` and exits 1:
  `.5` (no integer part) and `5.` (no fractional digit after the dot).
- R27: A within-range large power computes exactly rather than erroring: `2^1000` yields
  its exact 302-digit integer (its magnitude ≈ 1.07e301 is ≤ `sys.float_info.max`).
- R28: A numeric literal whose magnitude exceeds `sys.float_info.max` (e.g. a 400-digit
  integer) prints `error: numeric overflow` and exits 1, without constructing an oversized
  integer or raising CPython's int↔str-digit `ValueError`.
- R29: Compound/left-nested exponentiation whose result exceeds the magnitude bound
  (e.g. `9^9^9`, `(2^1000)^1000`, `100000^1000`) prints `error: numeric overflow` and
  exits 1 in bounded time (no hang), because over-bound powers are detected before being
  computed.
- R30: End-of-input disambiguation: `(2 +` (operand expected) prints
  `error: unexpected end of input`; `(2 + 3` (closing `)` expected) prints
  `error: unbalanced parentheses`.
- R31: `2^-3^2` evaluates to `2^(-(3^2))` = `2^-9` = `0.001953125` (right-associativity
  with unary minus as the exponent operand).
- R32: Large-exponent powers with a base of magnitude `≤ 1` are valid results, not
  overflows: `1^5000` → `1`, `0^5000` → `0`, `(-1)^100000` → `1`.
- R33: A small-magnitude non-whole result prints as a plain decimal, never scientific
  notation: `1/100000` → `0.00001`, `-1/100000` → `-0.00001`.
- R34: A `)` where an operand is expected but that matches an open `(` is
  `error: unexpected character ')'` (template 3): `()`, `( )`, and `(2 + )` all exit 1
  with that message; a `)` with no matching `(` (`2 + )`, `2 + 3)`) is
  `error: unbalanced parentheses` (template 4).
- R35: A flat same-precedence chain of argv-length (e.g. tens of thousands of `1+1+1+…`)
  evaluates to the correct sum and exits 0 without raising `RecursionError` (parse and
  eval of same-precedence chains are iterative).
- R36: When an input contains both a syntax error and an overflow, the syntax error is
  reported (parsing precedes evaluation): `2^9999 @` prints `error: unexpected character
  '@'`, not `error: numeric overflow`.

## Approval
Approved by human on 2026-07-06. Open non-blocking issues at approval:
- Tunable defaults chosen by the spec, revisit if needed: max nesting depth 100,
  magnitude ceiling `sys.float_info.max`, output rounding 10 decimal places.
- Control/non-printable characters that trigger template 3 are printed verbatim into the
  stderr error line (spec says "as-is"); could be escaped instead.
- `^` is the feature an impatient user would notice least if cut; kept in scope by
  explicit human choice, and it is what makes the heavy-parser panel fire in this dogfood.
- Implementation must add a `[project.scripts] calc = "calc:main"` entry point to
  `pyproject.toml` (currently absent).
- The round-3 panel fixes (float `^` OverflowError, float_info.max ceiling, fixed-point
  formatting, iterative flat chains) were determinate corrections applied after the
  3-round panel cap and hand-verified for consistency, not re-paneled by a fresh round.
