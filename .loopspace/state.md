# Loopspace State
version: 1
run_status: executing
current_phase: 2
current_task: 2.2

## Project Facts
- test: python3 -m pytest
- build/run: python3 calc.py "<expr>"
- stack: Python ≥3.10, standard library only; pytest for tests (pythonpath=["."], top-level calc.py)

## Tasks
| id  | status  | attempts | risk  |
|-----|---------|----------|-------|
| 1.1 | done    | 1        | heavy |
| 1.2 | done    | 1        | heavy |
| 1.3 | done    | 1        | heavy |
| 1.4 | done    | 1        | light |
| 1.5 | done    | 1        | heavy |
| 2.1 | done    | 1        | heavy |
| 2.2 | pending | 0        | heavy |
