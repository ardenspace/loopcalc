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
