# Handoff
version: 1
written: 2026-07-07
trigger: phase-boundary

## Where we are
Phase 1 complete and verified — 5 tasks (1.1–1.5), 59 tests green, committed. The full
four-operator calculator works end-to-end. Entering Phase 2 at task 2.1 (Exponentiation).
Phase 2 has two heavy tasks left: 2.1 `^` operator, 2.2 numeric-overflow safety net.

## Next session must know
- calc.py public surface (all landed): `tokenize(...)`, a recursive-descent parser
  (`_Parser.parse`), `evaluate(expr) -> int | float`, `format_result(value) -> str`,
  `CalcError` (carries an int template category + offending char + source position, with
  `.message()` returning the exact spec string), and `main(argv)` + `__main__` guard.
  pyproject has `[project.scripts] calc = "calc:main"`.
- CalcError template categories in use: 1 divide-by-zero, 2 unexpected-end-of-input,
  3 unexpected-character (carries char+pos), 4 unbalanced-parentheses. Template 5
  (numeric overflow) does NOT exist yet — Task 2.2 creates it.
- `^` (CARET) is ALREADY tokenized but no parser production consumes it, so `2^3`
  currently returns a template-3 error. Task 2.1 must wire the `^` grammar:
  right-associative, binds tighter than unary minus, unary minus allowed as the exponent
  operand (`2^-2`, `2^-3^2`), and the `^` RIGHT operand must be counted in the depth
  counter (so `2^2^2^…` chains can't RecursionError).
- Depth bound: `MAX_DEPTH=100`, an explicit counter checked BEFORE descending; currently
  covers parens + unary. Task 2.1 must extend it to the `^` right operand. Flat
  `+ - * /` chains are iterative (never recurse) — keep it that way.
- Arithmetic model: int literals→int, decimal→float; `+ - *` int if both int else float;
  `/` always float. Task 2.1: `^` = exact int when base & exponent are both int and
  exponent ≥ 0, else float power; `0^0 == 1`.
- Task 2.2 rules: magnitude ceiling = `sys.float_info.max`. Over-bound `^` must be
  detected BEFORE computing (predict result magnitude from base & exponent — never
  build the oversized value; this is what stops `9^9^9`/`(2^1000)^1000` from hanging).
  Catch `OverflowError` as a backstop (float `**` raises it; `float(bigint)` raises it).
  A numeric literal whose digit count implies out-of-range magnitude → template-5,
  rejected by digit count without constructing an oversized int. `0^-n` → template-1
  divide-by-zero. Non-real result (e.g. `(-4)^0.5` → complex) → template-5. Syntax errors
  (templates 2/3/4) are reported BEFORE overflow (parsing precedes evaluation).

## Watch out for
- Subprocess CLI tests (`subprocess.run([sys.executable, "calc.py", ...])`) are the
  faithful way to check the error contract: empty stdout on error, exactly one stderr
  line, no traceback, correct exit code.
- The mechanical failed-first stash (`git stash push -u -- calc.py`) reverts calc.py to
  the LAST COMMIT, not to empty — so a later task's tests fail via wrong-behavior, not
  just ImportError. That's expected and correct for the correctness lens.
- One earlier implementer dispatch derailed (echoed skill text, 0 tool-uses, no work). If
  a dispatch returns no real work, just re-dispatch a fresh implementer — no repo impact.
- Both remaining tasks are risk: heavy → each gets the 3-lens panel (security +
  test-integrity in parallel, then correctness alone).
