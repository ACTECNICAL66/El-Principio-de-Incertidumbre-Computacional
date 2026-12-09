"""Descriptive information-theory quantities for finite TSP instances.

These functions count tours, compute Shannon entropy for an explicit
probability distribution, and state the ideal Landauer cost of an explicit
number of irreversible bit erasures. None of these quantities is a lower
bound on TSP running time or a proof of P != NP.
"""

import math
from typing import Iterable, Sequence


BOLTZMANN_CONSTANT = 1.380649e-23  # J/K, exact SI value


def number_of_undirected_tours(n_cities: int) -> int:
    """Number of Hamiltonian cycles up to rotation and reversal in K_n."""
    if n_cities < 1:
        raise ValueError("n_cities debe ser al menos 1")
    if n_cities <= 2:
        return 1
    return math.factorial(n_cities - 1) // 2


def uniform_tour_entropy_bits(n_cities: int) -> float:
    """Entropy of a uniform distribution over tours, not instance hardness."""
    return math.log2(number_of_undirected_tours(n_cities))


def shannon_entropy_bits(probabilities: Iterable[float]) -> float:
    """Shannon entropy in bits for a finite, normalized distribution."""
    values = list(probabilities)
    if not values:
        raise ValueError("La distribución no puede estar vacía")
    if any(not math.isfinite(p) or p < 0 for p in values):
        raise ValueError("Las probabilidades deben ser finitas y no negativas")
    total = sum(values)
    if not math.isclose(total, 1.0, rel_tol=1e-9, abs_tol=1e-12):
        raise ValueError("Las probabilidades deben sumar 1")
    return -sum(p * math.log2(p) for p in values if p > 0)


def landauer_minimum_work(erased_bits: float, temperature_kelvin: float = 300.0) -> float:
    """Ideal k_B T ln(2) work per erased bit; not the energy of a computation.

    This expression applies to logically irreversible erasure under the
    assumptions of Landauer's principle. Reversible computation and the
    physical costs of measurement, control, error correction, and readout
    require a separate device-level model.
    """
    if not math.isfinite(erased_bits) or erased_bits < 0:
        raise ValueError("erased_bits debe ser finito y no negativo")
    if not math.isfinite(temperature_kelvin) or temperature_kelvin < 0:
        raise ValueError("La temperatura debe ser finita y no negativa")
    return erased_bits * BOLTZMANN_CONSTANT * temperature_kelvin * math.log(2)


# Backwards-compatible Spanish names retained for notebooks/users.
def entropia_shannon_tsp(n: int) -> float:
    """Alias descriptivo; no interpreta la entropía como dificultad."""
    return uniform_tour_entropy_bits(n)


def limite_energia_landauer(bits_adquiridos: float, temperatura: float = 300.0) -> float:
    """Deprecated legacy alias: ``bits_adquiridos`` means erased bits here."""
    return landauer_minimum_work(bits_adquiridos, temperatura)


if __name__ == "__main__":
    print("Conteo descriptivo de ciclos TSP (distribución uniforme hipotética)")
    print("La entropía del espacio no es una cota del tiempo de búsqueda.\n")
    for n in (10, 20, 50, 100):
        bits = uniform_tour_entropy_bits(n)
        print(f"n={n:3d} | tours={number_of_undirected_tours(n):.4e} | H_uniforme={bits:.2f} bits")
    print("\nEjemplo físico, no cota de ejecución:")
    print(f"Borrar irreversiblemente 1 bit a 300 K: {landauer_minimum_work(1):.3e} J")
