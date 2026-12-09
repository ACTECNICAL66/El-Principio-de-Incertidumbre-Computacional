"""Exact finite-state stochastic-thermodynamics model of an Ising anneal.

This is a deliberately small, auditable Markov model, not a hardware simulator.
It uses single-spin Metropolis updates at a fixed inverse temperature and a
control parameter lambda that scales the objective Hamiltonian from zero to
one. Probability distributions are propagated exactly over all 2**n states.

The model reports work, heat, system Shannon entropy and total entropy
production (all dimensionless energy/entropy quantities use the units supplied
by the caller). It makes no claim that these quantities lower-bound TSP time,
physical hardware energy, or complexity-theoretic running time.
"""

from __future__ import annotations

import argparse
import math
from dataclasses import dataclass
from typing import Sequence, Tuple


@dataclass(frozen=True)
class IsingInstance:
    """Ising objective E(s) = -sum_i h_i s_i - sum_(i,j) J_ij s_i s_j."""

    fields: Tuple[float, ...]
    couplings: Tuple[Tuple[int, int, float], ...]

    def __post_init__(self) -> None:
        if not self.fields:
            raise ValueError("La instancia debe tener al menos un spin")
        if any(not math.isfinite(value) for value in self.fields):
            raise ValueError("Los campos deben ser finitos")
        seen = set()
        n = len(self.fields)
        for i, j, coupling in self.couplings:
            if not (0 <= i < j < n):
                raise ValueError("Cada acoplamiento debe cumplir 0 <= i < j < n")
            if (i, j) in seen:
                raise ValueError("No se permiten acoplamientos duplicados")
            if not math.isfinite(coupling):
                raise ValueError("Los acoplamientos deben ser finitos")
            seen.add((i, j))

    @property
    def n_spins(self) -> int:
        return len(self.fields)

    def energy(self, state: int, lam: float = 1.0) -> float:
        """Energy of a bit-encoded state; bit 1 is spin +1, bit 0 is spin -1."""
        if not 0 <= state < (1 << self.n_spins):
            raise ValueError("El estado está fuera del espacio de configuraciones")
        if not math.isfinite(lam) or lam < 0:
            raise ValueError("lambda debe ser finito y no negativo")
        spins = [1 if (state >> i) & 1 else -1 for i in range(self.n_spins)]
        objective = -sum(h * spins[i] for i, h in enumerate(self.fields))
        objective -= sum(jij * spins[i] * spins[j] for i, j, jij in self.couplings)
        return lam * objective


def _validate_protocol(
    instance: IsingInstance,
    beta: float,
    lambda_schedule: Sequence[float],
) -> Tuple[float, ...]:
    if not math.isfinite(beta) or beta <= 0:
        raise ValueError("beta debe ser finito y positivo")
    schedule = tuple(float(value) for value in lambda_schedule)
    if not schedule or not math.isclose(schedule[0], 0.0, abs_tol=1e-12):
        raise ValueError("El protocolo debe comenzar en lambda=0 (estado inicial uniforme)")
    if any(not math.isfinite(value) or value < 0 or value > 1 for value in schedule):
        raise ValueError("Cada lambda debe ser finito y estar entre 0 y 1")
    if any(right < left for left, right in zip(schedule, schedule[1:])):
        raise ValueError("lambda debe ser monótono no decreciente")
    # Keep this check explicit so misuse does not silently allocate an enormous state space.
    if instance.n_spins > 20:
        raise ValueError("Este propagador exacto está limitado a 20 spins")
    return schedule


def _entropy_nats(probabilities: Sequence[float]) -> float:
    return -sum(p * math.log(p) for p in probabilities if p > 0.0)


@dataclass(frozen=True)
class AnnealingResult:
    beta: float
    lambda_schedule: Tuple[float, ...]
    updates_by_stage: Tuple[int, ...]
    total_updates: int
    success_probability: float
    ground_energy: float
    expected_objective_energy_final: float
    expected_work: float
    expected_heat_to_system: float
    expected_heat_to_bath: float
    delta_internal_energy: float
    first_law_residual: float
    system_entropy_change_kB: float
    entropy_production_kB: float
    equilibrium_success_probability: float
    equilibrium_free_energy_change: float
    expected_dissipated_work: float
    final_kl_to_equilibrium_nats: float
    jarzynski_exponential_work_average: float
    jarzynski_target: float
    jarzynski_residual: float


def _run_exact_anneal(
    instance: IsingInstance,
    beta: float,
    lambda_schedule: Sequence[float],
    updates_by_stage: Sequence[int],
) -> AnnealingResult:
    """Core exact propagator with an explicit update count for each interval."""
    schedule = _validate_protocol(instance, beta, lambda_schedule)
    updates_by_stage = tuple(updates_by_stage)
    if len(updates_by_stage) != len(schedule) - 1:
        raise ValueError("Debe especificarse un conteo de actualizaciones por intervalo")
    if any(not isinstance(count, int) or count < 0 for count in updates_by_stage):
        raise ValueError("Las actualizaciones por intervalo deben ser enteros no negativos")
    n_states = 1 << instance.n_spins
    n = instance.n_spins
    objective_energies = [instance.energy(state, 1.0) for state in range(n_states)]
    probabilities = [1.0 / n_states] * n_states  # Gibbs state at lambda=0.
    # Weighted path distribution for an exact Jarzynski-identity check.
    exp_work_weights = probabilities[:]
    initial_entropy = _entropy_nats(probabilities)
    expected_work = 0.0
    expected_heat_to_system = 0.0

    for stage_index, (lam_old, lam_new) in enumerate(zip(schedule, schedule[1:])):
        # Instantaneous change in the Hamiltonian at fixed microstate.
        expected_work += sum(
            p * (lam_new - lam_old) * objective_energies[state]
            for state, p in enumerate(probabilities)
        )
        exp_work_weights = [
            weight * math.exp(-beta * (lam_new - lam_old) * objective_energies[state])
            for state, weight in enumerate(exp_work_weights)
        ]

        # Markov updates at lambda_new. Propose one spin uniformly; accept with
        # Metropolis probability. Rejected proposals contribute to the self-loop.
        for _ in range(updates_by_stage[stage_index]):
            next_probabilities = [0.0] * n_states
            next_exp_work_weights = [0.0] * n_states
            heat_this_update = 0.0
            for state, p_state in enumerate(probabilities):
                weighted_state = exp_work_weights[state]
                outgoing_probability = 0.0
                energy_before = lam_new * objective_energies[state]
                for spin in range(n):
                    neighbour = state ^ (1 << spin)
                    delta_energy = lam_new * (objective_energies[neighbour] - objective_energies[state])
                    acceptance = 1.0 if delta_energy <= 0 else math.exp(-beta * delta_energy)
                    transition_probability = acceptance / n
                    next_probabilities[neighbour] += p_state * transition_probability
                    next_exp_work_weights[neighbour] += weighted_state * transition_probability
                    outgoing_probability += transition_probability
                    energy_after = lam_new * objective_energies[neighbour]
                    heat_this_update += p_state * transition_probability * (energy_after - energy_before)
                self_probability = 1.0 - outgoing_probability
                next_probabilities[state] += p_state * self_probability
                next_exp_work_weights[state] += weighted_state * self_probability
            probabilities = next_probabilities
            exp_work_weights = next_exp_work_weights
            expected_heat_to_system += heat_this_update

    final_lambda = schedule[-1]
    final_energies = [final_lambda * value for value in objective_energies]
    mean_energy_initial = 0.0  # Initial lambda is zero, so every state's energy is zero.
    mean_energy_final = sum(p * energy for p, energy in zip(probabilities, final_energies))
    delta_internal_energy = mean_energy_final - mean_energy_initial
    expected_heat_to_bath = -expected_heat_to_system
    first_law_residual = delta_internal_energy - expected_work - expected_heat_to_system
    system_entropy_change = _entropy_nats(probabilities) - initial_entropy
    entropy_production = system_entropy_change + beta * expected_heat_to_bath

    ground_energy = min(objective_energies)
    ground_states = {
        state for state, energy in enumerate(objective_energies)
        if math.isclose(energy, ground_energy, rel_tol=1e-12, abs_tol=1e-12)
    }
    success_probability = sum(probabilities[state] for state in ground_states)

    # Equilibrium reference for the final Hamiltonian. Compute log Z stably.
    log_weights = [-beta * energy for energy in final_energies]
    max_log_weight = max(log_weights)
    log_partition_final = max_log_weight + math.log(
        sum(math.exp(value - max_log_weight) for value in log_weights)
    )
    log_partition_initial = math.log(n_states)  # E(s, lambda=0)=0 for every state.
    equilibrium_probabilities = [
        math.exp(value - log_partition_final) for value in log_weights
    ]
    equilibrium_success_probability = sum(
        equilibrium_probabilities[state] for state in ground_states
    )
    final_kl = sum(
        p * math.log(p / q)
        for p, q in zip(probabilities, equilibrium_probabilities)
        if p > 0.0
    )
    free_energy_change = -(log_partition_final - log_partition_initial) / beta
    dissipated_work = expected_work - free_energy_change
    jarzynski_average = sum(exp_work_weights)
    jarzynski_target = math.exp(-beta * free_energy_change)

    return AnnealingResult(
        beta=beta,
        lambda_schedule=schedule,
        updates_by_stage=updates_by_stage,
        total_updates=sum(updates_by_stage),
        success_probability=success_probability,
        ground_energy=ground_energy,
        expected_objective_energy_final=sum(
            p * energy for p, energy in zip(probabilities, objective_energies)
        ),
        expected_work=expected_work,
        expected_heat_to_system=expected_heat_to_system,
        expected_heat_to_bath=expected_heat_to_bath,
        delta_internal_energy=delta_internal_energy,
        first_law_residual=first_law_residual,
        system_entropy_change_kB=system_entropy_change,
        entropy_production_kB=entropy_production,
        equilibrium_success_probability=equilibrium_success_probability,
        equilibrium_free_energy_change=free_energy_change,
        expected_dissipated_work=dissipated_work,
        final_kl_to_equilibrium_nats=final_kl,
        jarzynski_exponential_work_average=jarzynski_average,
        jarzynski_target=jarzynski_target,
        jarzynski_residual=jarzynski_average - jarzynski_target,
    )


def run_exact_anneal(
    instance: IsingInstance,
    beta: float,
    lambda_schedule: Sequence[float],
    updates_per_stage: int = 1,
) -> AnnealingResult:
    """Exact propagation with the same number of updates at every stage."""
    if not isinstance(updates_per_stage, int) or updates_per_stage < 1:
        raise ValueError("updates_per_stage debe ser un entero positivo")
    schedule = _validate_protocol(instance, beta, lambda_schedule)
    counts = (updates_per_stage,) * (len(schedule) - 1)
    return _run_exact_anneal(instance, beta, schedule, counts)


def run_exact_anneal_with_budget(
    instance: IsingInstance,
    beta: float,
    lambda_schedule: Sequence[float],
    total_updates: int,
) -> AnnealingResult:
    """Exact propagation with a fixed total number of updates.

    Updates are spread as evenly as possible across schedule intervals. The
    deterministic allocation is returned in ``result.updates_by_stage`` so
    comparisons remain auditable even when the budget is not divisible by the
    number of intervals.
    """
    if not isinstance(total_updates, int) or total_updates < 0:
        raise ValueError("total_updates debe ser un entero no negativo")
    schedule = _validate_protocol(instance, beta, lambda_schedule)
    intervals = len(schedule) - 1
    if intervals == 0 and total_updates != 0:
        raise ValueError("No se pueden asignar actualizaciones sin intervalos de protocolo")
    counts = [0] * intervals
    if total_updates:
        for update in range(total_updates):
            index = ((2 * update + 1) * intervals) // (2 * total_updates)
            counts[min(index, intervals - 1)] += 1
    return _run_exact_anneal(instance, beta, schedule, counts)


def transition_matrix(instance: IsingInstance, beta: float, lam: float) -> Tuple[Tuple[float, ...], ...]:
    """Return the one-update transition matrix, useful for verification/tests."""
    if not math.isfinite(beta) or beta <= 0:
        raise ValueError("beta debe ser finito y positivo")
    if not math.isfinite(lam) or not 0 <= lam <= 1:
        raise ValueError("lambda debe estar entre 0 y 1")
    if instance.n_spins > 10:
        raise ValueError("La matriz de transición densa solo se construye hasta 10 spins")
    n_states = 1 << instance.n_spins
    n = instance.n_spins
    energies = [instance.energy(state, lam) for state in range(n_states)]
    matrix = [[0.0] * n_states for _ in range(n_states)]
    for state in range(n_states):
        outgoing = 0.0
        for spin in range(n):
            neighbour = state ^ (1 << spin)
            delta = energies[neighbour] - energies[state]
            accept = 1.0 if delta <= 0 else math.exp(-beta * delta)
            probability = accept / n
            matrix[state][neighbour] = probability
            outgoing += probability
        matrix[state][state] = 1.0 - outgoing
    return tuple(tuple(row) for row in matrix)


def frustrated_triangle() -> IsingInstance:
    """Three antiferromagnetically coupled spins: a minimal frustrated instance."""
    return IsingInstance(
        fields=(0.3, 0.2, 0.1),
        couplings=((0, 1, -1.0), (0, 2, -1.0), (1, 2, -1.0)),
    )


def main() -> None:
    parser = argparse.ArgumentParser(description="Experimento Ising estocástico con propagación exacta")
    parser.add_argument("--beta", type=float, default=2.0, help="inversa de temperatura en unidades del modelo")
    budget_group = parser.add_mutually_exclusive_group()
    budget_group.add_argument("--total-updates", type=int, default=None, help="presupuesto total fijo, repartido entre etapas (predeterminado: 128)")
    budget_group.add_argument("--updates", type=int, default=None, help="alternativa: actualizaciones por etapa; total crece con el número de etapas")
    parser.add_argument("--stages", type=int, nargs="+", default=[2, 8, 32], help="número de etapas para comparar")
    args = parser.parse_args()
    if args.total_updates is None and args.updates is None:
        args.total_updates = 128
    if (args.total_updates is not None and args.total_updates < 0) or (args.updates is not None and args.updates < 1):
        parser.error("--total-updates debe ser no negativo y --updates debe ser positivo")
    if any(stage < 1 for stage in args.stages):
        parser.error("todos los valores de --stages deben ser positivos")

    instance = frustrated_triangle()
    print("Ising de triángulo frustrado; distribución propagada exactamente (sin error Monte Carlo)")
    print("Magnitudes energéticas en unidades adimensionales del ejemplo; no son joules ni datos de hardware.\n")
    budget_label = (
        f"presupuesto fijo de {args.total_updates} actualizaciones"
        if args.total_updates is not None
        else f"{args.updates} actualizaciones por intervalo (presupuesto variable)"
    )
    print(f"Comparación: {budget_label}")
    print("etapas  conteos por intervalo  P éxito  P_eq  W  Q_baño  Σ/kB  KL/kB  resid. 1ª ley  resid. identidad  resid. Jarzynski")
    for stages in args.stages:
        schedule = tuple(index / stages for index in range(stages + 1))
        if args.total_updates is not None:
            result = run_exact_anneal_with_budget(instance, args.beta, schedule, args.total_updates)
        else:
            result = run_exact_anneal(instance, args.beta, schedule, args.updates)
        identity_residual = (
            args.beta * result.expected_dissipated_work
            - result.entropy_production_kB
            - result.final_kl_to_equilibrium_nats
        )
        print(
            f"{stages:6d}  {str(result.updates_by_stage):22s}  {result.success_probability:7.5f}  "
            f"{result.equilibrium_success_probability:7.5f}  {result.expected_work:7.4f}  "
            f"{result.expected_heat_to_bath:7.4f}  {result.entropy_production_kB:6.4f}  "
            f"{result.final_kl_to_equilibrium_nats:6.4f}  {result.first_law_residual:11.2e}  "
            f"{identity_residual:16.2e}  {result.jarzynski_residual:16.2e}"
        )
    print("\nEste experimento caracteriza este modelo finito; no implica una cota universal ni P != NP.")


if __name__ == "__main__":
    main()
