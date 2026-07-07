# Journal
version: 1

## [1.1] attempt 1 — PASS
- implementer: hand-written single-pass tokenizer + typed CalcError (template 3), 16 tests
- tdd-evidence: tests/test_tokenizer.py — failed-first ModuleNotFoundError confirmed (calc.py stashed → import error, restored)
- panel: correctness PASS / security PASS / test-integrity PASS
- files: calc.py, tests/test_tokenizer.py

## [1.2] attempt 1 — PASS
- implementer: evaluate() with recursive-descent parser; iterative left-folds for + - * / (R35), depth-bounded paren/unary recursion (R22); reuses tokenizer + CalcError
- tdd-evidence: tests/test_eval_core.py — failed-first ImportError (no evaluate) confirmed via stash
- panel: correctness PASS / security PASS / test-integrity PASS
- files: calc.py, tests/test_eval_core.py

## [1.3] attempt 1 — PASS
- implementer: templates 1/2/4 + )/EOF tie-breaks, divide-by-zero guard, exact-text CalcError.message() renderer
- tdd-evidence: tests/test_errors.py — failed-first "8 failed" confirmed via stash (calc.py reverts to 1.2 state, tie-break tests fail 3≠4)
- panel: correctness PASS / security PASS / test-integrity PASS
- files: calc.py, tests/test_errors.py

## [1.4] attempt 1 — PASS
- implementer: format_result(int|float)->str; int via str() (exact), float via f"{:.10f}" strip, -0→0
- tdd-evidence: tests/test_format.py — failed-first ImportError (no format_result in HEAD) confirmed by verifier
- verifier: PASS — 50/50; big-int exactness, no-sci-notation, -0 collapse all correct; in scope
- note: first dispatch derailed (0 tool-uses, no work); re-dispatched fresh, no repo impact
- files: calc.py, tests/test_format.py

## [1.5] attempt 1 — PASS
- implementer: main() + __main__ guard; argv single-space join; CalcError→one stderr line+exit1, no traceback; [project.scripts] calc=calc:main
- tdd-evidence: tests/test_cli.py — failed-first "7 failed" confirmed via stash (calc.py+pyproject stashed → CLI tests fail)
- panel: correctness PASS / security PASS / test-integrity PASS
- files: calc.py, pyproject.toml, tests/test_cli.py

## [phase 1] verified — 59 tests green; tokenizer→parser→evaluator→format_result→CLI seams intact, error contract holds, `^` tokenized-but-unwired errors cleanly. Handoff written (phase-boundary).

## [2.1] attempt 1 — PASS
- implementer: `_power` production between `_unary` and `_primary`; base=primary, right operand via `_unary` (right-assoc, unary-minus allowed), computed with `**`; `^` right operand counted by `_descend` depth counter; no overflow/template-5 (Task 2.2's job)
- tdd-evidence: tests/test_exponent.py — failed-first "1 passed, 10 failed" confirmed via stash (calc.py reverts to 1.5 state; `^`-value tests fail, deep-chain test passes pre-impl as expected)
- panel: correctness PASS (70 passed = 59+11) / security PASS (no eval/exec; `**` on parsed numerics only) / test-integrity PASS (all 7 criteria have distinguishing tests, 512≠64, 18≠36, RecursionError excluded by CalcError-only raises)
- files: calc.py, tests/test_exponent.py

## [2.2] attempt 1 — FAIL
- implementer: `_checked_power` predicts magnitude via `exp*log10(abs(base))` pre-compute; exact-int within log band compared to float_info.max; float OverflowError/complex/non-finite backstop; literals rejected by significant-digit count; `0^-n`→template1; corpus test 33 vectors+100 fuzz (seed 1234) under 1s subprocess timeout
- panel: security FAIL / test-integrity PASS / correctness NOT RUN (security FAIL is definitive & reproduced — cannot be outvoted; tests pass so correctness could not surface this untested hole)
- findings (merged, lens-tagged):
  1. [security] Literal digit-count guard counts SIGNIFICANT digits (after `lstrip("0")`), but CPython's int↔str 4300-digit cap counts ALL digit chars. A leading-zero-padded literal `"0"*5000+"5"` → tokenizer accepts as one NUMBER token → significant="5" (len 1, guard passes) → `int(text)` on the 5001-char string raises uncaught ValueError → traceback, exit uncaught (violates R20/R28). Reproduced live. Fix: gate on TOTAL digit length (`len(text)` / count of digit chars) not significant-digit count, before calling `int()`; and/or wrap `int()` mapping ValueError → TEMPLATE_NUMERIC_OVERFLOW as a backstop.

## [2.2] attempt 2 — PASS
- implementer: hardened the integer-literal guard — `int()` is fed only the significant part (`text.lstrip("0") or "0"`), already bounded ≤~309 chars by the magnitude check, so no over-cap string reaches `int()`; kept attempt-1's `_checked_power` log-magnitude pre-check, float OverflowError/complex/non-finite backstop, `0^-n`→template1, evaluate() non-finite fold guard (R21)
- tdd-evidence: tests/test_overflow.py — failed-first `assert evaluate("0"*5000+"5")==5` → ValueError "Exceeds the limit (4300 digits)"; failed-first re-proven mechanically under stash (23 overflow tests fail on task-2.1 calc.py)
- panel: correctness PASS (218 passed; 9^9^9=0.031s, (2^1000)^1000=0.024s, no hang; no scope creep) / security PASS (no over-cap string reaches int() for any argv; live probes clean, no traceback/hang) / test-integrity PASS (new regression tests real & distinguishing, no acceptance test gutted)
- contested: #1 confirmed — the crash was real & is fixed (security), AND the leading-zero literal `"0"*5000+"5"` correctly evaluates to 5 not overflow per R28 (magnitude 5 < float_info.max); the original finding's overflow-expectation was factually wrong; genuinely-huge `"5"+"0"*5000`→template-5
- files: calc.py, tests/test_overflow.py

## [phase 2] verified — 218 tests green; `^` operator (right-assoc, binds tighter than unary minus) + numeric-overflow safety net integrate cleanly; full R1–R36 end-to-end CLI sweep matches spec, 17 adversarial inputs (control chars, 200 parens, long `^` chains, 5000-digit/5000-leading-zero literals, `9^9^9^9^9`, non-ASCII) all exit 0/1 with one line, no traceback/hang; no eval/exec/compile; no scope drift.

## [run] COMPLETE — full spec (R1–R36) delivered across 2 phases, 7 tasks. Totals: 7 tasks, 1 retry (task 2.2 attempt 1 FAILed on a security finding — leading-zero-padded literal ValueError crash — fixed attempt 2, which also correctly contested the finding's overflow-expectation), 0 re-plans, 0 halts. 218 tests green.
