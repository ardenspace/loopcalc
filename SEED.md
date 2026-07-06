# Seed idea — arithmetic expression evaluator CLI

> This is a **seed**, not a spec. Run `/loopspec` and let its interview sharpen
> it — company/user/engineer lenses will pin down scope, error semantics, and
> edge cases. Everything below is just the starting point.

## One-liner

A command-line calculator that evaluates an arithmetic expression string and
prints the result — a real tokenizer → parser → evaluator, not `eval()`.

## Rough behaviour

```
calc "2 + 3 * 4"      -> 14         # precedence
calc "(2 + 3) * 4"    -> 20         # parentheses
calc "10 / 4"         -> 2.5        # real division
calc "-5 + 3"         -> -2         # unary minus
calc "2 ^ 10"         -> 1024       # exponent (optional)
calc "1 / 0"          -> error: divide by zero          (exit code 1)
calc "2 +"            -> error: unexpected end of input  (exit code 1)
calc "2 @ 3"          -> error: unexpected character '@' (exit code 1)
calc "(2 + 3"         -> error: unbalanced parentheses   (exit code 1)
```

Operators: `+ - * /` (and maybe `^`), parentheses, unary minus, integer and
decimal literals, arbitrary whitespace. Malformed input must never crash or
`eval` — it must produce a clean error message and a non-zero exit code.

## Why this shape (for the dogfood)

- **Pure logic, zero dependencies, no I/O beyond stdin/stdout** — the loop can't
  halt on an `external-blocker`.
- **Crisp, machine-checkable criteria** — every behaviour above is a one-line
  test with a known answer.
- **Light + heavy mix** — tokenizer and individual operators are `light`; the
  **parser** is `heavy` because malformed/untrusted input is a trust boundary
  (it must degrade to a clean error, never a crash or an injection into `eval`).
  That guarantees the three-lens heavy panel runs at least once.

## Suggested stack

Python + pytest (already scaffolded here: `pyproject.toml` configures pytest
with `pythonpath = ["."]`, so a top-level `calc.py` imports straight into
`tests/`). Test command: `python3 -m pytest`.

## Explicit non-goals (keep it small)

No variables, no functions, no REPL, no config files, no floating-point display
formatting rules beyond "print the number". One phase of parsing, one of
evaluation, done.
