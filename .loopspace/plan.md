# Plan: loopcalc — arithmetic expression evaluator CLI
version: 1
status: approved

## Phase 1: Core calculator (`+ - * /`, parens, unary minus)
Goal: a working `calc` CLI that evaluates four-operator expressions with correct
precedence and clean errors, printing spec-exact output.
Phase acceptance: `evaluate()` and the `calc` CLI return correct results for `+ - * /`,
parentheses, and unary minus with correct precedence/associativity and spec-exact number
formatting; every malformed input in this grammar produces the exact template 1–4 error
on stderr with exit 1 and nothing on stdout; `python3 -m pytest` is green. Exponent and
the numeric-overflow class arrive in Phase 2, so oversized numbers (huge literals, huge
products) are explicitly out of Phase 1 scope and may still error uncleanly until 2.2.

### Task 1.1: Tokenizer
risk: heavy
covers: R11, R17, R26
files: calc.py, tests/test_tokenizer.py
acceptance:
- tokenizes "2 + 3" into number and operator tokens, ignoring spaces
- ignores tab, newline, carriage return, form feed, and vertical tab between tokens, so
  "2+\t3" produces the same tokens as "2+3"
- "10.5" tokenizes as a single number token; recognizes `^`, `(`, and `)` as tokens
- each emitted token carries its source position (start index) so later tasks can point at
  the offending character in an error
- an illegal character raises a typed error tagged template 3 carrying that character and
  its position: "2 @ 3" carries '@'
- a leading-dot literal ".5" raises a template-3 error carrying '.'
- a trailing-dot literal "5." raises a template-3 error carrying '.'
- no input byte (including a control byte like "\x07" or non-ASCII like "é") ever raises
  an uncaught exception — every rejection is the typed template-3 error

### Task 1.2: Parser & evaluator core (valid expressions)
risk: heavy
covers: R1, R2, R3, R4, R12, R22, R25, R35
files: calc.py, tests/test_eval_core.py
acceptance:
- evaluate("2 + 3 * 4") == 14 (multiplication binds tighter)
- evaluate("(2 + 3) * 4") == 20 (parentheses override precedence)
- evaluate("10 / 4") == 2.5 (real division)
- evaluate("10 - 2 - 3") == 5 (left-associative)
- evaluate("-5 + 3") == -2 (unary minus on leading operand)
- evaluate("--5") == 5 (stacked unary minus)
- a flat chain of 20000 "+1" terms evaluates to the correct sum with no RecursionError
  (same-precedence chains parsed and evaluated iteratively)
- input nested past the depth bound (e.g. 200 leading "(") raises a typed template-3 error
  at the offending '(' with no RecursionError
- the calc.py source contains no call to `eval(`, `exec(`, or `compile(` (asserted by a
  source-inspection test)

### Task 1.3: Syntax & runtime error taxonomy (templates 1–4 + tie-breaks)
risk: heavy
covers: R14, R15, R16, R18, R19, R30, R34
files: calc.py, tests/test_errors.py
acceptance:
- "1 / 0" raises the template-1 divide-by-zero typed error
- "2 +" raises template-2 (unexpected end of input)
- "" and "   " each raise template-2
- "2 3" raises template-3 carrying '3'; "* 3" raises template-3 carrying '*'
- "(2 + 3" raises template-4 (unbalanced parentheses); "2 + 3)" raises template-4
- "(2 +" raises template-2 (operand expected, not unbalanced parentheses)
- "()" and "(2 + )" each raise template-3 carrying ')' (a `)` matching an open `(` where
  an operand is expected)
- "2 + )" raises template-4 (a `)` with no matching open `(`)
- each raised error carries exactly one of the five template categories and its exact
  message text matches the spec (e.g. "error: unexpected character ')'")

### Task 1.4: Output formatting
risk: light
covers: R9, R10, R33
files: calc.py, tests/test_format.py
acceptance:
- an int result formats via str(): format(14) == "14" and format(2**60) == str(2**60)
- a whole-valued float formats with no decimal point: format(2.0) == "2"
- format(2.5) == "2.5"; format(1/8) == "0.125"
- format(10/3) == "3.3333333333" (10 decimal places)
- format(0.1 + 0.2) == "0.3"
- format(1/100000) == "0.00001" and format(-1/100000) == "-0.00001" (no scientific
  notation)
- format(0) == "0", format(0.0) == "0", and format(-0.0) == "0" (never "-0")

### Task 1.5: CLI wrapper & error contract
risk: heavy
covers: R13, R24
files: calc.py, pyproject.toml, tests/test_cli.py
acceptance:
- `python3 calc.py "2 + 3 * 4"` writes "14\n" to stdout, nothing to stderr, exits 0
- `python3 calc.py 2 + 3` (multiple argv) writes "5" (argv joined with single spaces)
- `python3 calc.py "1 / 0"` writes nothing to stdout, "error: divide by zero\n" to
  stderr, exits 1
- `python3 calc.py` with no arguments writes "error: unexpected end of input" to stderr,
  exits 1
- every error path writes exactly one line to stderr and exits 1
- no domain error ever prints a Python traceback to stderr
- pyproject.toml declares `[project.scripts]` with `calc = "calc:main"`

## Phase 2: Exponentiation + numeric-overflow safety
Goal: add the `^` operator and the bounded-domain safety net so the full spec holds and
no input can crash or hang.
Phase acceptance: `^` behaves per the operator semantics (right-associative, binds tighter
than unary minus, unary minus permitted as exponent operand); every overflow, depth, and
non-real vector produces the exact template-5 (or template-1 for `0^-n`) error with no
crash, traceback, or hang; every worked example in spec.md Requirements R1–R36 passes
end-to-end and the adversarial corpus passes; `python3 -m pytest` is green.

### Task 2.1: Exponentiation operator
risk: heavy
covers: R5, R6, R7, R8, R22, R31
files: calc.py, tests/test_exponent.py
note: computes powers directly for in-range operands; the over-bound / overflow rejection
lands in Task 2.2, so 2.1 and 2.2 land as a pair within Phase 2 (an over-bound `^` may
hang between them, which the Phase 2 verifier checks only after both land).
acceptance:
- evaluate("2 ^ 10") == 1024
- evaluate("2^3^2") == 512 (right-associative)
- evaluate("-2^2") == -4 (`^` binds tighter than unary minus)
- evaluate("2^-2") == 0.25 (unary minus permitted as exponent operand)
- evaluate("2^-3^2") == 0.001953125 (right-assoc with unary-minus exponent operand)
- evaluate("2 * 3 ^ 2") == 18 (`^` binds tighter than `*`)
- a "2^2^2^…^2" chain longer than the depth bound raises a typed template-3 error with no
  RecursionError

### Task 2.2: Numeric-overflow / magnitude safety net
risk: heavy
covers: R20, R21, R23, R27, R28, R29, R32, R36
files: calc.py, tests/test_overflow.py
acceptance:
- evaluate("2^1000") == 2**1000 exactly (within range, computed and returned)
- "2^2000" raises template-5 (numeric overflow, integer power over the magnitude bound)
- "10 ^ 400" raises template-5 (integer result over float_info.max)
- "1.5 ^ 100000" raises template-5 (float `**` OverflowError mapped, not an uncaught error)
- "(-4)^0.5" raises template-5 (non-real / complex result)
- "9^9^9" raises template-5 in under 1 second (pre-checked, no hang)
- "(2^1000)^1000" raises template-5 in under 1 second (pre-checked, no hang)
- "0^-1" raises template-1 (divide by zero, not overflow)
- a 400-digit integer literal raises template-5 with no ValueError and no hang
- evaluate("1^5000") == 1, evaluate("0^5000") == 0, evaluate("(-1)^100000") == 1
- "2^9999 @" raises template-3 carrying '@' (syntax error reported before overflow)
- an adversarial corpus — the R21/R22/R28/R29 vectors plus a fixed set of fuzz strings
  generated from a pinned RNG seed — run under a 1-second per-case timeout, every case
  either returns a value or raises a typed template error; none raises an uncaught
  exception, prints a traceback, or times out

## Re-plans
