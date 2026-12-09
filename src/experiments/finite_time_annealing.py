"""Finite-duration continuous-time Glauber dynamics on a binary energy landscape.

The supplied Ising example is pairwise, while the same finite-state dynamics
also accepts higher-order CNF penalty landscapes. Controls are piecewise
constant: lambda switches are instantaneous and their work is counted, then
Glauber transitions run for a positive duration. Actuator overhead is excluded.

Uniformization propagates distributions and integrates heat without Monte Carlo
sampling. The exact state-space limit for timed propagation is 10 bits; the
optional dense generator helper is restricted to 8 bits.
"""

from __future__ import annotations

import argparse
import math
from dataclasses import dataclass
from typing import Protocol, Sequence, Tuple

from src.experiments.thermodynamic_annealing import _entropy_nats, frustrated_triangle


class BinaryEnergyLandscape(Protocol):
    """Finite objective with ``energy(state, lam) == lam * energy(state, 1)``."""

    n_spins: int

    def energy(self, state: int, lam: float = 1.0) -> float: ...


@dataclass(frozen=True)
class TimedAnnealingResult:
    beta: float
    attempt_rate_per_spin: float
    energy_offset: float
    lambda_schedule: Tuple[float, ...]
    segment_durations: Tuple[float, ...]
    total_time: float
    success_probability: float
    equilibrium_success_probability: float
    expected_objective_energy_final: float
    expected_work: float
    expected_heat_to_system: float
    expected_heat_to_bath: float
    delta_internal_energy: float
    first_law_residual: float
    system_entropy_change_kB: float
    entropy_production_kB: float
    equilibrium_free_energy_change: float
    expected_dissipated_work: float
    final_kl_to_equilibrium_nats: float
    jarzynski_exponential_work_average: float
    jarzynski_target: float
    jarzynski_residual: float
    final_state_probabilities: Tuple[float, ...]


MAX_TIMED_SPINS = 10


def _glauber_rate(delta_energy: float, beta: float, attempt_rate: float) -> float:
    z = beta * delta_energy
    if z >= 0:
        exp_neg_z = math.exp(-z) if z < 746 else 0.0
        return attempt_rate * exp_neg_z / (1.0 + exp_neg_z)
    return attempt_rate / (1.0 + math.exp(z))


def glauber_generator(
    instance: BinaryEnergyLandscape,
    beta: float,
    lam: float,
    attempt_rate_per_spin: float,
) -> Tuple[Tuple[float, ...], ...]:
    """Dense continuous-time Glauber generator for tests and tiny systems."""
    if not isinstance(instance.n_spins, int) or instance.n_spins < 1:
        raise ValueError("n_spins debe ser un entero positivo")
    if not math.isfinite(beta) or beta <= 0:
        raise ValueError("beta debe ser finito y positivo")
    if not math.isfinite(lam) or not 0 <= lam <= 1:
        raise ValueError("lambda debe estar entre 0 y 1")
    if not math.isfinite(attempt_rate_per_spin) or attempt_rate_per_spin <= 0:
        raise ValueError("attempt_rate_per_spin debe ser finito y positivo")
    if instance.n_spins > 8:
        raise ValueError("El generador denso está limitado a 8 bits")

    n_states = 1 << instance.n_spins
    energies = [instance.energy(state, lam) for state in range(n_states)]
    generator = [[0.0] * n_states for _ in range(n_states)]
    for state in range(n_states):
        exit_rate = 0.0
        for spin in range(instance.n_spins):
            neighbour = state ^ (1 << spin)
            rate = _glauber_rate(energies[neighbour] - energies[state], beta, attempt_rate_per_spin)
            generator[state][neighbour] = rate
            exit_rate += rate
        generator[state][state] = -exit_rate
    return tuple(tuple(row) for row in generator)


def _glauber_uniformization_rows(instance, beta, lam, attempt_rate_per_spin):
    """Sparse rows of R=I+Q/Lambda plus the instantaneous heat-rate vector."""
    n_states = 1 << instance.n_spins
    n = instance.n_spins
    exit_rate_bound = n * attempt_rate_per_spin
    energies = [instance.energy(state, lam) for state in range(n_states)]
    rows = []
    heat_rates = []
    for state in range(n_states):
        outgoing = 0.0
        heat_rate = 0.0
        transitions = []
        for spin in range(n):
            neighbour = state ^ (1 << spin)
            delta = energies[neighbour] - energies[state]
            rate = _glauber_rate(delta, beta, attempt_rate_per_spin)
            transitions.append((neighbour, rate / exit_rate_bound))
            outgoing += rate
            heat_rate += rate * delta
        rows.append([(state, 1.0 - outgoing / exit_rate_bound), *transitions])
        heat_rates.append(heat_rate)
    return rows, heat_rates, exit_rate_bound


def _clean_distribution(values):
    cleaned = [0.0 if -1e-13 < value < 0.0 else float(value) for value in values]
    if any(value < 0 for value in cleaned):
        raise ArithmeticError("La uniformización produjo una probabilidad negativa significativa")
    total = sum(cleaned)
    if not math.isclose(total, 1.0, rel_tol=1e-10, abs_tol=1e-12):
        raise ArithmeticError(f"La distribución perdió normalización: suma={total}")
    return [value / total for value in cleaned]


def _uniformized_evolution(vector, rows, exit_rate_bound, duration, heat_rates=None):
    """Apply exp(Q*t) and integrate a state reward using uniformization.

    Poisson tails are truncated below 1e-14 per substep; long intervals are
    split so exit_rate_bound * dt <= 8. Rows encode R as sparse edges.
    """
    if duration == 0:
        return list(vector), 0.0
    substeps = max(1, math.ceil(exit_rate_bound * duration / 8.0))
    dt = duration / substeps
    current = list(vector)
    integrated_reward = 0.0
    x = exit_rate_bound * dt
    for _ in range(substeps):
        term_vector = current
        poisson_weight = math.exp(-x)
        cumulative = 0.0
        evolved = [0.0] * len(current)
        reward = 0.0
        k = 0
        while True:
            for state, value in enumerate(term_vector):
                evolved[state] += poisson_weight * value
            tail_after_k = max(0.0, 1.0 - cumulative - poisson_weight)
            if heat_rates is not None and tail_after_k:
                reward += (tail_after_k / exit_rate_bound) * sum(
                    value * heat_rates[state] for state, value in enumerate(term_vector)
                )
            cumulative += poisson_weight
            if cumulative >= 1.0 - 1e-14:
                break
            following = [0.0] * len(current)
            for state, value in enumerate(term_vector):
                if value:
                    for target, probability in rows[state]:
                        following[target] += value * probability
            term_vector = following
            k += 1
            poisson_weight *= x / k
            if k > 1000:
                raise ArithmeticError("Uniformización no convergió dentro del límite de términos")
        current = evolved
        integrated_reward += reward
    return current, integrated_reward


def run_finite_time_anneal(
    instance: BinaryEnergyLandscape,
    beta: float,
    lambda_schedule: Sequence[float],
    segment_durations: Sequence[float],
    attempt_rate_per_spin: float,
    energy_offset: float = 0.0,
) -> TimedAnnealingResult:
    """Run exact finite-time binary-landscape dynamics with one isothermal bath.

    The landscape must scale linearly with lambda: E_lambda(x)=lambda*E_1(x).
    Every lambda switch is instantaneous and its work is included. The energy
    landscape then evolves under Glauber dynamics for the specified duration.
    `attempt_rate_per_spin` maps to inverse-time units if durations are physical.
    `energy_offset` adds lambda*C; it shifts work/free energy but not rates.
    """
    schedule = tuple(float(value) for value in lambda_schedule)
    durations = tuple(float(value) for value in segment_durations)
    if not isinstance(instance.n_spins, int) or instance.n_spins < 1:
        raise ValueError("n_spins debe ser un entero positivo")
    if instance.n_spins > MAX_TIMED_SPINS:
        raise ValueError(f"La propagación exacta está limitada a {MAX_TIMED_SPINS} bits")
    if not math.isfinite(beta) or beta <= 0:
        raise ValueError("beta debe ser finito y positivo")
    if not math.isfinite(attempt_rate_per_spin) or attempt_rate_per_spin <= 0:
        raise ValueError("attempt_rate_per_spin debe ser finito y positivo")
    if not math.isfinite(energy_offset):
        raise ValueError("energy_offset debe ser finito")
    if not schedule or not math.isclose(schedule[0], 0.0, abs_tol=1e-12):
        raise ValueError("El protocolo debe comenzar en lambda=0")
    if any(not math.isfinite(value) or not 0 <= value <= 1 for value in schedule):
        raise ValueError("Cada lambda debe estar entre 0 y 1")
    if any(right < left for left, right in zip(schedule, schedule[1:])):
        raise ValueError("lambda debe ser monótono no decreciente")
    if len(durations) != len(schedule) - 1:
        raise ValueError("Se necesita una duración por intervalo de lambda")
    if any(not math.isfinite(duration) or duration <= 0 for duration in durations):
        raise ValueError("Todas las duraciones deben ser finitas y positivas")

    n_states = 1 << instance.n_spins
    objective_energies = [instance.energy(state, 1.0) for state in range(n_states)]
    probabilities = [1.0 / n_states] * n_states
    exp_work_weights = probabilities[:]
    initial_entropy = _entropy_nats(probabilities)
    expected_work = 0.0
    expected_heat_to_system = 0.0

    for lam_old, lam_new, duration in zip(schedule, schedule[1:], durations):
        delta_lambda = lam_new - lam_old
        expected_work += delta_lambda * (
            sum(p * objective_energies[state] for state, p in enumerate(probabilities))
            + energy_offset
        )
        exp_work_weights = [
            weight * math.exp(-beta * delta_lambda * (objective_energies[state] + energy_offset))
            for state, weight in enumerate(exp_work_weights)
        ]

        rows, heat_rates, exit_rate_bound = _glauber_uniformization_rows(
            instance, beta, lam_new, attempt_rate_per_spin
        )
        probabilities, integrated_heat = _uniformized_evolution(
            probabilities, rows, exit_rate_bound, duration, heat_rates
        )
        expected_heat_to_system += integrated_heat
        probabilities = _clean_distribution(probabilities)
        exp_work_weights, _ = _uniformized_evolution(
            exp_work_weights, rows, exit_rate_bound, duration
        )

    final_lambda = schedule[-1]
    final_energies = [final_lambda * (value + energy_offset) for value in objective_energies]
    delta_internal_energy = sum(p * e for p, e in zip(probabilities, final_energies))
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

    log_weights = [-beta * energy for energy in final_energies]
    max_log_weight = max(log_weights)
    log_z_final = max_log_weight + math.log(sum(math.exp(x - max_log_weight) for x in log_weights))
    log_z_initial = math.log(n_states)
    equilibrium_probabilities = [math.exp(x - log_z_final) for x in log_weights]
    equilibrium_success = sum(equilibrium_probabilities[state] for state in ground_states)
    final_kl = sum(
        p * math.log(p / q)
        for p, q in zip(probabilities, equilibrium_probabilities)
        if p > 0
    )
    free_energy_change = -(log_z_final - log_z_initial) / beta
    dissipated_work = expected_work - free_energy_change
    jarzynski_average = sum(exp_work_weights)
    jarzynski_target = math.exp(-beta * free_energy_change)

    return TimedAnnealingResult(
        beta=beta,
        attempt_rate_per_spin=attempt_rate_per_spin,
        energy_offset=energy_offset,
        lambda_schedule=schedule,
        segment_durations=durations,
        total_time=sum(durations),
        success_probability=success_probability,
        equilibrium_success_probability=equilibrium_success,
        expected_objective_energy_final=sum(
            p * value for p, value in zip(probabilities, objective_energies)
        ),
        expected_work=expected_work,
        expected_heat_to_system=expected_heat_to_system,
        expected_heat_to_bath=expected_heat_to_bath,
        delta_internal_energy=delta_internal_energy,
        first_law_residual=first_law_residual,
        system_entropy_change_kB=system_entropy_change,
        entropy_production_kB=entropy_production,
        equilibrium_free_energy_change=free_energy_change,
        expected_dissipated_work=dissipated_work,
        final_kl_to_equilibrium_nats=final_kl,
        jarzynski_exponential_work_average=jarzynski_average,
        jarzynski_target=jarzynski_target,
        jarzynski_residual=jarzynski_average - jarzynski_target,
        final_state_probabilities=tuple(probabilities),
    )


def main() -> None:
    parser = argparse.ArgumentParser(description="Ising anneal de tiempo finito con dinámica Glauber")
    parser.add_argument("--beta", type=float, default=1.2)
    parser.add_argument("--time", type=float, default=0.7, help="tiempo total del protocolo en unidades elegidas")
    parser.add_argument("--rate", type=float, default=1.4, help="tasa de intento por spin; inversa de tiempo")
    parser.add_argument("--stages", type=int, nargs="+", default=[2, 4, 8, 16, 64])
    args = parser.parse_args()
    if args.time <= 0 or args.rate <= 0 or any(stage < 1 for stage in args.stages):
        parser.error("time, rate y cada valor de stages deben ser positivos")

    instance = frustrated_triangle()
    print("Rampa escalonada de lambda: mismo tiempo total; Glauber continuo, propagación determinista")
    print("Los saltos de control tienen trabajo contado, pero el overhead del actuador no se modela.\n")
    print("etapas  tiempo  P éxito  P_eq  W  Q_baño  Σ/kB  resid. 1ª ley  resid. Jarzynski")
    for stages in args.stages:
        schedule = tuple(i / stages for i in range(stages + 1))
        durations = (args.time / stages,) * stages
        result = run_finite_time_anneal(
            instance, args.beta, schedule, durations, args.rate
        )
        print(
            f"{stages:6d}  {result.total_time:6.3f}  {result.success_probability:7.5f}  "
            f"{result.equilibrium_success_probability:7.5f}  {result.expected_work:7.4f}  "
            f"{result.expected_heat_to_bath:7.4f}  {result.entropy_production_kB:6.4f}  "
            f"{result.first_law_residual:12.2e}  {result.jarzynski_residual:16.2e}"
        )


if __name__ == "__main__":
    main()
