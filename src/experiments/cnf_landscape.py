"""Exact random k-SAT instances as finite binary energy landscapes.

The objective is the number of unsatisfied clauses, E(x). It is a k-local
pseudo-Boolean Hamiltonian (k=2 or 3), not necessarily a pairwise Ising/QUBO
Hamiltonian. State enumeration provides exact satisfiability and ground-state
counts for small n; no asymptotic hardness conclusion follows from these toys.
"""

from __future__ import annotations

import math
import random
from dataclasses import dataclass
from typing import Sequence, Tuple

Literal = Tuple[int, bool]  # (variable index, positive means x_i, else not x_i)
Clause = Tuple[Literal, ...]


@dataclass(frozen=True)
class CNFInstance:
    n_spins: int
    clauses: Tuple[Clause, ...]

    def __post_init__(self) -> None:
        if self.n_spins < 1:
            raise ValueError("n_spins debe ser positivo")
        if not self.clauses:
            raise ValueError("La fórmula debe tener al menos una cláusula")
        widths = {len(clause) for clause in self.clauses}
        if len(widths) != 1:
            raise ValueError("La fórmula debe ser k-CNF uniforme")
        for clause in self.clauses:
            if len(clause) not in (2, 3):
                raise ValueError("Solo se admiten instancias 2-SAT o 3-SAT")
            indices = [index for index, _ in clause]
            if len(set(indices)) != len(indices):
                raise ValueError("Cada cláusula debe usar variables distintas")
            if any(not 0 <= index < self.n_spins for index in indices):
                raise ValueError("Índice de variable fuera de rango")

    @property
    def k(self) -> int:
        sizes = {len(clause) for clause in self.clauses}
        if len(sizes) != 1:
            raise ValueError("La fórmula debe ser k-CNF uniforme para identificar k")
        return next(iter(sizes))

    @property
    def n_clauses(self) -> int:
        return len(self.clauses)

    def clause_satisfied(self, state: int, clause: Clause) -> bool:
        return any(
            bool((state >> index) & 1) if positive else not bool((state >> index) & 1)
            for index, positive in clause
        )

    def unsatisfied_count(self, state: int) -> int:
        if not 0 <= state < (1 << self.n_spins):
            raise ValueError("Estado fuera de rango")
        return sum(not self.clause_satisfied(state, clause) for clause in self.clauses)

    def energy(self, state: int, lam: float = 1.0) -> float:
        if not math.isfinite(lam) or lam < 0:
            raise ValueError("lambda debe ser finito y no negativo")
        return lam * self.unsatisfied_count(state)

    def satisfying_states(self) -> Tuple[int, ...]:
        return tuple(
            state for state in range(1 << self.n_spins)
            if self.unsatisfied_count(state) == 0
        )

    def ground_states(self) -> Tuple[int, ...]:
        energies = [self.unsatisfied_count(state) for state in range(1 << self.n_spins)]
        minimum = min(energies)
        return tuple(state for state, energy in enumerate(energies) if energy == minimum)

    def is_satisfiable(self) -> bool:
        return bool(self.satisfying_states())


def random_k_sat(n_spins: int, k: int, alpha: float, seed: int) -> CNFInstance:
    """Generate m=round(alpha*n) random k-clauses, with distinct variables.

    Variables are sampled without replacement within each clause, signs are
    independent fair bits, and clauses are sampled with replacement across
    the formula. The returned seed and exact clauses should be recorded.
    """
    if n_spins < k or k not in (2, 3):
        raise ValueError("n_spins must be >= k, with k equal to 2 or 3")
    if not math.isfinite(alpha) or alpha <= 0:
        raise ValueError("alpha debe ser finito y positivo")
    rng = random.Random(seed)
    n_clauses = max(1, round(alpha * n_spins))
    clauses = []
    for _ in range(n_clauses):
        variables = rng.sample(range(n_spins), k)
        clauses.append(tuple((var, bool(rng.getrandbits(1))) for var in variables))
    return CNFInstance(n_spins, tuple(clauses))
