# Loopspace State
version: 1
run_status: executing
current_phase: 1
current_task: 1.1

## Project Facts
- test: python3 -m pytest
- build/run: python3 calc.py "<expr>"
- stack: Python ≥3.10, standard library only; pytest for tests (pythonpath=["."], top-level calc.py)

## Tasks
| id  | status  | attempts | risk  |
|-----|---------|----------|-------|
| 1.1 | pending | 0        | heavy |
| 1.2 | pending | 0        | heavy |
| 1.3 | pending | 0        | heavy |
| 1.4 | pending | 0        | light |
| 1.5 | pending | 0        | heavy |
| 2.1 | pending | 0        | heavy |
| 2.2 | pending | 0        | heavy |
