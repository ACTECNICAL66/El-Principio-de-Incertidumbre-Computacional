"""Exact reduction of weighted Max-2-SAT penalties to a QUBO and Ising form.

Assignments x_i are bits. A clause is (i, positive_i, j, positive_j), where a
positive literal is x_i and a negative literal is not x_i. Each clause adds a
positive penalty exactly when both literals are false. The returned Ising
constant offset is retained because it shifts work/free energy under lambda
scaling even though it does not affect spin-flip rates.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Sequence, Tuple

from src.experiments.thermodynamic_annealing import IsingInstance

Clause = Tuple[int, bool, int, bool]


@dataclass(frozen=True)
class Qubo:
    n_variables: int
    linear: Tuple[float, ...]
    quadratic: Tuple[Tuple[int, int, float], ...]
    offset: float = 0.0

    def __post_init__(self) -> None:
        if self.n_variables < 1 or len(self.linear) != self.n_variables:
            raise ValueError("Dimensión QUBO inválida")
        if not all(math.isfinite(v) for v in self.linear) or not math.isfinite(self.offset):
            raise ValueError("Coeficientes QUBO deben ser finitos")
        seen = set()
        for i, j, coefficient in self.quadratic:
            if not (0 <= i < j < self.n_variables):
                raise ValueError("Cada término cuadrático debe cumplir 0 <= i < j < n")
            if (i, j) in seen:
                raise ValueError("No se permiten términos cuadráticos duplicados")
            if not math.isfinite(coefficient):
                raise ValueError("Coeficientes QUBO deben ser finitos")
            seen.add((i, j))

    def energy(self, assignment: Sequence[int]) -> float:
        if len(assignment) != self.n_variables or any(bit not in (0, 1) for bit in assignment):
            raise ValueError("La asignación debe tener n bits binarios")
        value = self.offset + sum(a * bit for a, bit in zip(self.linear, assignment))
        value += sum(coef * assignment[i] * assignment[j] for i, j, coef in self.quadratic)
        return value

    def energy_from_state(self, state: int) -> float:
        if not 0 <= state < (1 << self.n_variables):
            raise ValueError("Estado fuera de rango")
        return self.energy(tuple((state >> i) & 1 for i in range(self.n_variables)))


def weighted_max2sat_qubo(n_variables: int, clauses: Sequence[Tuple[int, bool, int, bool, float]]) -> Qubo:
    """Build a QUBO whose energy is the total weight of unsatisfied 2-SAT clauses."""
    if n_variables < 1:
        raise ValueError("n_variables debe ser positivo")
    linear = [0.0] * n_variables
    quadratic = {}
    offset = 0.0
    for i, positive_i, j, positive_j, weight in clauses:
        if not (0 <= i < n_variables and 0 <= j < n_variables):
            raise ValueError("Cada cláusula debe usar dos variables válidas")
        if not math.isfinite(weight) or weight <= 0:
            raise ValueError("El peso de cada cláusula debe ser finito y positivo")
        # False-literal indicator: x for ¬x, (1-x) for x.
        c_i, a_i = (1.0, -1.0) if positive_i else (0.0, 1.0)
        c_j, a_j = (1.0, -1.0) if positive_j else (0.0, 1.0)
        offset += weight * c_i * c_j
        if i == j:
            # Boolean idempotence x_i**2 = x_i turns a repeated-literal
            # clause (including a unit clause) back into a linear QUBO term.
            linear[i] += weight * (a_i * c_j + c_i * a_j + a_i * a_j)
        else:
            linear[i] += weight * a_i * c_j
            linear[j] += weight * c_i * a_j
            pair = (min(i, j), max(i, j))
            quadratic[pair] = quadratic.get(pair, 0.0) + weight * a_i * a_j
    terms = tuple((i, j, value) for (i, j), value in sorted(quadratic.items()) if value != 0.0)
    return Qubo(n_variables, tuple(linear), terms, offset)


def qubo_to_ising(qubo: Qubo) -> Tuple[IsingInstance, float]:
    """Map x_i=(1+s_i)/2 to E_Ising plus an explicit constant energy offset."""
    spin_linear = [coefficient / 2.0 for coefficient in qubo.linear]
    spin_couplings = []
    constant = qubo.offset + sum(qubo.linear) / 2.0
    for i, j, coefficient in qubo.quadratic:
        constant += coefficient / 4.0
        spin_linear[i] += coefficient / 4.0
        spin_linear[j] += coefficient / 4.0
        spin_couplings.append((i, j, -coefficient / 4.0))
    fields = tuple(-value for value in spin_linear)
    instance = IsingInstance(fields=fields, couplings=tuple(spin_couplings))
    return instance, constant


def demo_max2sat_formula():
    """Three-variable 2-SAT formula with the unique solution (1, 0, 1)."""
    return (
        (0, True, 0, True, 1.0),      # x1 OR x1  => x1
        (1, False, 1, False, 1.0),    # NOT x2 OR NOT x2 => NOT x2
        (2, True, 2, True, 1.0),      # x3 OR x3 => x3
        (0, True, 1, True, 1.0),      # x1 OR x2
        (1, False, 2, True, 1.0),     # NOT x2 OR x3
    )
