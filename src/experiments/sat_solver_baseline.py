"""Small deterministic DPLL baseline for auditing generated k-SAT formulas.

The counters are algorithmic work proxies for this deliberately simple solver;
wall-clock time is included only as a local diagnostic, never as a hardness claim.
"""

from __future__ import annotations

from dataclasses import dataclass
from time import perf_counter
from typing import Dict

from src.experiments.cnf_landscape import CNFInstance


@dataclass(frozen=True)
class DPLLResult:
    satisfiable: bool
    decisions: int
    unit_propagations: int
    conflicts: int
    elapsed_seconds: float


def solve_dpll(instance: CNFInstance) -> DPLLResult:
    """Solve by unit propagation and fixed-order binary branching."""
    clauses = instance.clauses
    decisions = 0
    propagations = 0
    conflicts = 0

    def search(assignments: Dict[int, bool]) -> bool:
        nonlocal decisions, propagations, conflicts
        assignment = dict(assignments)
        while True:
            forced = None
            for clause in clauses:
                if any(assignment.get(i) == positive for i, positive in clause):
                    continue
                undecided = [(i, positive) for i, positive in clause if i not in assignment]
                if not undecided:
                    conflicts += 1
                    return False
                if len(undecided) == 1:
                    forced = undecided[0]
                    break
            if forced is None:
                break
            variable, value = forced
            if variable in assignment:
                # A forced literal contradicts an earlier assignment.
                if assignment[variable] != value:
                    conflicts += 1
                    return False
            else:
                assignment[variable] = value
                propagations += 1

        # Every clause satisfied means the partial assignment is a witness.
        if all(any(assignment.get(i) == positive for i, positive in c) for c in clauses):
            return True
        candidates = sorted({i for c in clauses for i, _ in c if i not in assignment})
        if not candidates:
            conflicts += 1
            return False
        variable = candidates[0]
        for value in (False, True):
            decisions += 1
            branch = dict(assignment)
            branch[variable] = value
            if search(branch):
                return True
        return False

    start = perf_counter()
    satisfiable = search({})
    elapsed = perf_counter() - start
    return DPLLResult(satisfiable, decisions, propagations, conflicts, elapsed)
