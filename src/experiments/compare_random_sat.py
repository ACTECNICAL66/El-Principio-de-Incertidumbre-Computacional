"""Reproducible finite-size sweep of random 2-SAT/3-SAT with Glauber dynamics.

The default experiment uses exact state propagation for n=4,6,8, multiple
seeds, and densities on either side of the requested 3-SAT reference near
alpha=4.26. It is not a hardness or phase-transition measurement.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
import statistics
from collections import defaultdict
from pathlib import Path
from typing import Iterable

from src.experiments.cnf_landscape import random_k_sat
from src.experiments.finite_time_annealing import run_finite_time_anneal
from src.experiments.sat_solver_baseline import solve_dpll


ROW_FIELDS = [
    "k", "n_spins", "seed", "instance_seed", "alpha_requested", "n_clauses", "alpha_realized",
    "formula_satisfiable", "n_satisfying_assignments", "clauses_json", "beta",
    "attempt_rate_per_spin", "stages", "total_time", "success_probability_ground_states",
    "satisfying_probability", "equilibrium_satisfying_probability",
    "expected_objective_energy_final", "expected_objective_energy_per_clause",
    "expected_work", "expected_work_per_clause", "expected_heat_to_bath",
    "expected_heat_to_bath_per_clause", "entropy_production_kB",
    "entropy_production_kB_per_clause", "dissipated_work", "dissipated_work_per_clause",
    "final_kl_to_equilibrium_nats", "dpll_satisfiable", "dpll_decision_attempts",
    "dpll_unit_propagations", "dpll_conflicts", "dpll_elapsed_seconds",
    "first_law_residual", "jarzynski_residual",
]


def _condition_seed(base_seed: int, n_spins: int, k: int, alpha: float) -> int:
    """Derive independent deterministic streams for each sweep condition."""
    key = f"{base_seed}|{n_spins}|{k}|{alpha:.12g}".encode("ascii")
    return int.from_bytes(hashlib.sha256(key).digest()[:8], "big")


def _evaluate_instance(instance, k, alpha, seed, instance_seed, beta, total_time, attempt_rate_per_spin, stages):
    schedule = tuple(i / stages for i in range(stages + 1))
    durations = (total_time / stages,) * stages
    result = run_finite_time_anneal(
        instance,
        beta=beta,
        lambda_schedule=schedule,
        segment_durations=durations,
        attempt_rate_per_spin=attempt_rate_per_spin,
    )
    satisfying_states = instance.satisfying_states()
    sat_probability = sum(result.final_state_probabilities[state] for state in satisfying_states)
    weights = [math.exp(-beta * instance.energy(state, 1.0)) for state in range(1 << instance.n_spins)]
    equilibrium_sat_probability = sum(weights[state] for state in satisfying_states) / sum(weights)
    satisfiable = bool(satisfying_states)
    solver = solve_dpll(instance)
    if solver.satisfiable != satisfiable:
        raise AssertionError("El solver DPLL y la enumeración exacta discrepan sobre satisfacibilidad")
    m = instance.n_clauses

    return {
        "k": k,
        "n_spins": instance.n_spins,
        "seed": seed,
        "instance_seed": instance_seed,
        "alpha_requested": alpha,
        "n_clauses": m,
        "alpha_realized": m / instance.n_spins,
        "formula_satisfiable": satisfiable,
        "n_satisfying_assignments": len(satisfying_states),
        "clauses_json": json.dumps(instance.clauses, separators=(",", ":")),
        "beta": beta,
        "attempt_rate_per_spin": attempt_rate_per_spin,
        "stages": stages,
        "total_time": result.total_time,
        "success_probability_ground_states": result.success_probability,
        "satisfying_probability": sat_probability,
        "equilibrium_satisfying_probability": equilibrium_sat_probability,
        "expected_objective_energy_final": result.expected_objective_energy_final,
        "expected_objective_energy_per_clause": result.expected_objective_energy_final / m,
        "expected_work": result.expected_work,
        "expected_work_per_clause": result.expected_work / m,
        "expected_heat_to_bath": result.expected_heat_to_bath,
        "expected_heat_to_bath_per_clause": result.expected_heat_to_bath / m,
        "entropy_production_kB": result.entropy_production_kB,
        "entropy_production_kB_per_clause": result.entropy_production_kB / m,
        "dissipated_work": result.expected_dissipated_work,
        "dissipated_work_per_clause": result.expected_dissipated_work / m,
        "final_kl_to_equilibrium_nats": result.final_kl_to_equilibrium_nats,
        "dpll_satisfiable": solver.satisfiable,
        "dpll_decision_attempts": solver.decisions,
        "dpll_unit_propagations": solver.unit_propagations,
        "dpll_conflicts": solver.conflicts,
        "dpll_elapsed_seconds": solver.elapsed_seconds,
        "first_law_residual": result.first_law_residual,
        "jarzynski_residual": result.jarzynski_residual,
    }


def compare_instances(
    n_spins: int = 6,
    seeds: tuple[int, ...] = (0, 1, 2, 3, 4),
    alpha_2sat: float = 0.5,
    alpha_3sat: float = 4.26,
    beta: float = 2.0,
    total_time: float = 1.0,
    attempt_rate_per_spin: float = 1.0,
    stages: int = 16,
) -> list[dict[str, object]]:
    """Run the original two-condition pilot with matched physical controls."""
    if not 3 <= n_spins <= 10:
        raise ValueError("n_spins debe estar entre 3 y 10 (enumeración exacta)")
    if not seeds:
        raise ValueError("Se requiere al menos una semilla")
    if stages < 1 or not math.isfinite(total_time) or total_time <= 0:
        raise ValueError("stages y total_time deben ser positivos")
    if not math.isfinite(beta) or beta <= 0 or not math.isfinite(attempt_rate_per_spin) or attempt_rate_per_spin <= 0:
        raise ValueError("beta y attempt_rate_per_spin deben ser positivos")

    rows = []
    for k, alpha in ((2, alpha_2sat), (3, alpha_3sat)):
        for seed in seeds:
            instance = random_k_sat(n_spins, k, alpha, seed)
            rows.append(_evaluate_instance(
                instance, k, alpha, seed, seed, beta, total_time, attempt_rate_per_spin, stages
            ))
    return rows


def run_sweep(
    sizes: Iterable[int] = (4, 6, 8),
    seeds: Iterable[int] = range(30),
    alpha_2sat_values: Iterable[float] = (0.5, 0.9),
    alpha_3sat_values: Iterable[float] = (3.8, 4.26, 4.7),
    beta: float = 2.0,
    total_time: float = 1.0,
    attempt_rate_per_spin: float = 1.0,
    stages: int = 16,
) -> list[dict[str, object]]:
    """Run an auditable size/density/seed sweep; deterministic dynamics per row."""
    sizes, seeds = tuple(sizes), tuple(seeds)
    alpha_2sat_values, alpha_3sat_values = tuple(alpha_2sat_values), tuple(alpha_3sat_values)
    if not sizes or any(not 3 <= n <= 10 for n in sizes):
        raise ValueError("Cada tamaño debe estar entre 3 y 10")
    if not seeds or len(set(seeds)) != len(seeds):
        raise ValueError("Las semillas deben ser una colección no vacía sin duplicados")
    if stages < 1 or not math.isfinite(total_time) or total_time <= 0:
        raise ValueError("stages y total_time deben ser positivos")
    if not math.isfinite(beta) or beta <= 0 or not math.isfinite(attempt_rate_per_spin) or attempt_rate_per_spin <= 0:
        raise ValueError("beta y attempt_rate_per_spin deben ser positivos")

    rows = []
    for n in sizes:
        for k, alphas in ((2, alpha_2sat_values), (3, alpha_3sat_values)):
            for alpha in alphas:
                for seed in seeds:
                    instance_seed = _condition_seed(seed, n, k, alpha)
                    instance = random_k_sat(n, k, alpha, instance_seed)
                    rows.append(_evaluate_instance(
                        instance, k, alpha, seed, instance_seed, beta, total_time,
                        attempt_rate_per_spin, stages
                    ))
    return rows


_T_CRITICAL_975 = {
    1: 12.706, 2: 4.303, 3: 3.182, 4: 2.776, 5: 2.571, 6: 2.447,
    7: 2.365, 8: 2.306, 9: 2.262, 10: 2.228, 11: 2.201, 12: 2.179,
    13: 2.160, 14: 2.145, 15: 2.131, 16: 2.120, 17: 2.110, 18: 2.101,
    19: 2.093, 20: 2.086, 21: 2.080, 22: 2.074, 23: 2.069, 24: 2.064,
    25: 2.060, 26: 2.056, 27: 2.052, 28: 2.048, 29: 2.045, 30: 2.042,
}


def _mean_t_interval(values: list[float]) -> tuple[float, float, float, float]:
    mean = statistics.mean(values)
    if len(values) < 2:
        return mean, 0.0, mean, mean
    sd = statistics.stdev(values)
    critical = _T_CRITICAL_975.get(len(values) - 1, 1.96 if len(values) > 30 else 2.0)
    half_width = critical * sd / math.sqrt(len(values))
    return mean, sd, mean - half_width, mean + half_width


def _wilson_interval(successes: int, n: int) -> tuple[float, float]:
    if n == 0:
        return 0.0, 0.0
    z = 1.959963984540054
    p = successes / n
    denominator = 1 + z * z / n
    center = (p + z * z / (2 * n)) / denominator
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / denominator
    return max(0.0, center - half), min(1.0, center + half)


SUMMARY_METRICS = (
    "satisfying_probability", "expected_work", "expected_work_per_clause",
    "expected_heat_to_bath", "expected_heat_to_bath_per_clause",
    "dissipated_work", "dissipated_work_per_clause", "entropy_production_kB",
    "entropy_production_kB_per_clause", "dpll_decision_attempts", "dpll_unit_propagations",
    "dpll_conflicts",
)


def summarize_rows(rows: list[dict[str, object]]) -> list[dict[str, object]]:
    """Group by size/k/requested density; return t and Wilson 95% intervals."""
    groups = defaultdict(list)
    for row in rows:
        key = (int(row["n_spins"]), int(row["k"]), float(row["alpha_requested"]))
        groups[key].append(row)

    summaries = []
    for (n, k, alpha), group in sorted(groups.items()):
        successes = sum(bool(row["formula_satisfiable"]) for row in group)
        wilson_low, wilson_high = _wilson_interval(successes, len(group))
        summary: dict[str, object] = {
            "n_spins": n,
            "k": k,
            "alpha_requested": alpha,
            "alpha_realized": statistics.mean(float(row["alpha_realized"]) for row in group),
            "n_clauses": int(group[0]["n_clauses"]),
            "n_instances": len(group),
            "n_satisfiable": successes,
            "satisfiable_fraction": successes / len(group),
            "satisfiable_fraction_wilson95_low": wilson_low,
            "satisfiable_fraction_wilson95_high": wilson_high,
        }
        for metric in SUMMARY_METRICS:
            values = [float(row[metric]) for row in group]
            mean, sd, low, high = _mean_t_interval(values)
            summary[f"{metric}_mean"] = mean
            summary[f"{metric}_sd"] = sd
            summary[f"{metric}_t95_low"] = low
            summary[f"{metric}_t95_high"] = high
        satisfiable_rows = [row for row in group if bool(row["formula_satisfiable"])]
        conditional = [float(row["satisfying_probability"]) for row in satisfiable_rows]
        if conditional:
            mean, sd, low, high = _mean_t_interval(conditional)
        else:
            mean = sd = low = high = 0.0
        summary.update({
            "satisfying_probability_conditional_on_sat_mean": mean,
            "satisfying_probability_conditional_on_sat_sd": sd,
            "satisfying_probability_conditional_on_sat_t95_low": low,
            "satisfying_probability_conditional_on_sat_t95_high": high,
            "dpll_elapsed_seconds_median": statistics.median(
                float(row["dpll_elapsed_seconds"]) for row in group
            ),
        })
        summaries.append(summary)
    return summaries


def write_csv(path: Path, rows: list[dict[str, object]]) -> None:
    if not rows:
        raise ValueError("No hay filas para guardar")
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sizes", type=int, nargs="+", default=[4, 6, 8])
    parser.add_argument("--seeds", type=int, nargs="+", default=list(range(30)))
    parser.add_argument("--alpha-2sat", type=float, nargs="+", default=[0.5, 0.9])
    parser.add_argument("--alpha-3sat", type=float, nargs="+", default=[3.8, 4.26, 4.7])
    parser.add_argument("--beta", type=float, default=2.0)
    parser.add_argument("--time", type=float, default=1.0)
    parser.add_argument("--rate", type=float, default=1.0)
    parser.add_argument("--stages", type=int, default=16)
    parser.add_argument("--output", type=Path, default=Path("results/random_sat_comparison_sweep.csv"))
    parser.add_argument("--summary-output", type=Path, default=Path("results/random_sat_comparison_summary.csv"))
    args = parser.parse_args()
    rows = run_sweep(
        sizes=args.sizes,
        seeds=args.seeds,
        alpha_2sat_values=args.alpha_2sat,
        alpha_3sat_values=args.alpha_3sat,
        beta=args.beta,
        total_time=args.time,
        attempt_rate_per_spin=args.rate,
        stages=args.stages,
    )
    summaries = summarize_rows(rows)
    write_csv(args.output, rows)
    write_csv(args.summary_output, summaries)
    print(f"Instancias: {len(rows)}; condiciones: {len(summaries)}")
    print(f"Datos: {args.output}\nResumen con intervalos: {args.summary_output}")
    print("n  k  alpha solicitada/real  SAT/n  P_sat media [IC 95% t]")
    for row in summaries:
        print(
            f"{row['n_spins']:1d}  {row['k']}  {row['alpha_requested']:.3f}/"
            f"{row['alpha_realized']:.3f}  {row['n_satisfiable']}/{row['n_instances']}  "
            f"{row['satisfying_probability_mean']:.4f} "
            f"[{row['satisfying_probability_t95_low']:.4f}, "
            f"{row['satisfying_probability_t95_high']:.4f}]"
        )


if __name__ == "__main__":
    main()
