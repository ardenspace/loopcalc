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
