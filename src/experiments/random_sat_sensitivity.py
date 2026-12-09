"""Fixed-instance sensitivity analysis over beta and finite protocol duration."""

from __future__ import annotations

import argparse
import csv
import json
import math
import statistics
from collections import defaultdict
from pathlib import Path
from typing import Iterable

from src.experiments.cnf_landscape import random_k_sat
from src.experiments.compare_random_sat import (
    _condition_seed,
    _mean_t_interval,
    _wilson_interval,
    write_csv,
)
from src.experiments.finite_time_annealing import run_finite_time_anneal


SENSITIVITY_FIELDS = (
    "k", "n_spins", "seed", "instance_seed", "alpha_requested", "alpha_realized",
    "n_clauses", "formula_satisfiable", "n_satisfying_assignments", "clauses_json",
    "beta", "total_time", "attempt_rate_per_spin", "stages",
    "satisfying_probability", "equilibrium_satisfying_probability",
    "expected_work", "expected_work_per_clause", "expected_heat_to_bath",
    "expected_heat_to_bath_per_clause", "dissipated_work", "dissipated_work_per_clause",
    "entropy_production_kB", "entropy_production_kB_per_clause",
    "final_kl_to_equilibrium_nats", "first_law_residual", "jarzynski_residual",
)


def run_sensitivity(
    n_spins: int = 6,
    seeds: Iterable[int] = range(30),
    alpha_2sat: float = 0.5,
    alpha_3sat: float = 4.26,
    betas: Iterable[float] = (1.0, 2.0, 4.0),
    total_times: Iterable[float] = (0.25, 1.0, 4.0),
    attempt_rate_per_spin: float = 1.0,
    stages: int = 16,
) -> list[dict[str, object]]:
    """Cross beta/time settings on the same seeded formulas for each k class."""
    seeds, betas, total_times = tuple(seeds), tuple(betas), tuple(total_times)
    if not 3 <= n_spins <= 10:
        raise ValueError("n_spins debe estar entre 3 y 10")
    if not seeds or len(set(seeds)) != len(seeds):
        raise ValueError("Se requiere una lista no vacía de semillas sin duplicados")
    if not betas or any(not math.isfinite(x) or x <= 0 for x in betas) or len(set(betas)) != len(betas):
        raise ValueError("Los beta deben ser positivos, finitos y no duplicados")
    if not total_times or any(not math.isfinite(x) or x <= 0 for x in total_times) or len(set(total_times)) != len(total_times):
        raise ValueError("Los tiempos deben ser positivos, finitos y no duplicados")
    if not math.isfinite(attempt_rate_per_spin) or attempt_rate_per_spin <= 0 or stages < 1:
        raise ValueError("La tasa y stages deben ser positivos")

    rows = []
    for k, alpha in ((2, alpha_2sat), (3, alpha_3sat)):
        for seed in seeds:
            instance_seed = _condition_seed(seed, n_spins, k, alpha)
            instance = random_k_sat(n_spins, k, alpha, instance_seed)
            satisfying_states = instance.satisfying_states()
            satisfiable = bool(satisfying_states)
            clause_json = json.dumps(instance.clauses, separators=(",", ":"))
            objective_energies = [instance.energy(state, 1.0) for state in range(1 << n_spins)]
            m = instance.n_clauses
            for beta in betas:
                for total_time in total_times:
                    schedule = tuple(i / stages for i in range(stages + 1))
                    durations = (total_time / stages,) * stages
                    result = run_finite_time_anneal(
                        instance, beta, schedule, durations, attempt_rate_per_spin
                    )
                    sat_probability = sum(
                        result.final_state_probabilities[state] for state in satisfying_states
                    )
                    weights = [math.exp(-beta * energy) for energy in objective_energies]
                    equilibrium_sat_probability = sum(weights[s] for s in satisfying_states) / sum(weights)
                    rows.append({
                        "k": k,
                        "n_spins": n_spins,
                        "seed": seed,
                        "instance_seed": instance_seed,
                        "alpha_requested": alpha,
                        "alpha_realized": m / n_spins,
                        "n_clauses": m,
                        "formula_satisfiable": satisfiable,
                        "n_satisfying_assignments": len(satisfying_states),
                        "clauses_json": clause_json,
                        "beta": beta,
                        "total_time": total_time,
                        "attempt_rate_per_spin": attempt_rate_per_spin,
                        "stages": stages,
                        "satisfying_probability": sat_probability,
                        "equilibrium_satisfying_probability": equilibrium_sat_probability,
                        "expected_work": result.expected_work,
                        "expected_work_per_clause": result.expected_work / m,
                        "expected_heat_to_bath": result.expected_heat_to_bath,
                        "expected_heat_to_bath_per_clause": result.expected_heat_to_bath / m,
                        "dissipated_work": result.expected_dissipated_work,
                        "dissipated_work_per_clause": result.expected_dissipated_work / m,
                        "entropy_production_kB": result.entropy_production_kB,
                        "entropy_production_kB_per_clause": result.entropy_production_kB / m,
                        "final_kl_to_equilibrium_nats": result.final_kl_to_equilibrium_nats,
                        "first_law_residual": result.first_law_residual,
                        "jarzynski_residual": result.jarzynski_residual,
                    })
    return rows


def summarize_sensitivity(rows: list[dict[str, object]]) -> list[dict[str, object]]:
    groups = defaultdict(list)
    for row in rows:
        key = (
            int(row["k"]), int(row["n_spins"]), float(row["alpha_requested"]),
            float(row["beta"]), float(row["total_time"]),
        )
        groups[key].append(row)
    summaries = []
    summary_groups = {}
    metrics = (
        "satisfying_probability", "dissipated_work_per_clause",
        "expected_work_per_clause", "entropy_production_kB_per_clause",
        "final_kl_to_equilibrium_nats",
    )
    for (k, n, alpha, beta, total_time), group in sorted(groups.items()):
        n_sat = sum(bool(row["formula_satisfiable"]) for row in group)
        wilson_low, wilson_high = _wilson_interval(n_sat, len(group))
        summary: dict[str, object] = {
            "k": k,
            "n_spins": n,
            "alpha_requested": alpha,
            "alpha_realized": float(group[0]["alpha_realized"]),
            "n_clauses": int(group[0]["n_clauses"]),
            "beta": beta,
            "total_time": total_time,
            "n_instances": len(group),
            "n_satisfiable": n_sat,
            "satisfiable_fraction": n_sat / len(group),
            "satisfiable_fraction_wilson95_low": wilson_low,
            "satisfiable_fraction_wilson95_high": wilson_high,
        }
        for metric in metrics:
            values = [float(row[metric]) for row in group]
            mean, sd, low, high = _mean_t_interval(values)
            summary[f"{metric}_mean"] = mean
            summary[f"{metric}_sd"] = sd
            summary[f"{metric}_t95_low"] = low
            summary[f"{metric}_t95_high"] = high
        summaries.append(summary)
        summary_groups[(k, n, alpha, beta, total_time)] = group

    for summary in summaries:
        key = (
            int(summary["k"]), int(summary["n_spins"]), float(summary["alpha_requested"]),
            float(summary["beta"]), float(summary["total_time"]),
        )
        reference_key = (key[0], key[1], key[2], 2.0, 1.0)
        reference_rows = summary_groups.get(reference_key)
        current_rows = summary_groups[key]
        for metric in ("satisfying_probability", "dissipated_work_per_clause"):
            prefix = f"paired_delta_{metric}_vs_beta2_time1"
            if reference_rows is None:
                summary[f"{prefix}_mean"] = None
                summary[f"{prefix}_sd"] = None
                summary[f"{prefix}_t95_low"] = None
                summary[f"{prefix}_t95_high"] = None
                continue
            reference_by_seed = {int(row["seed"]): float(row[metric]) for row in reference_rows}
            differences = [
                float(row[metric]) - reference_by_seed[int(row["seed"])]
                for row in current_rows if int(row["seed"]) in reference_by_seed
            ]
            mean, sd, low, high = _mean_t_interval(differences)
            summary[f"{prefix}_mean"] = mean
            summary[f"{prefix}_sd"] = sd
            summary[f"{prefix}_t95_low"] = low
            summary[f"{prefix}_t95_high"] = high
    return summaries


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--n", type=int, default=6)
    parser.add_argument("--seeds", type=int, nargs="+", default=list(range(30)))
    parser.add_argument("--alpha-2sat", type=float, default=0.5)
    parser.add_argument("--alpha-3sat", type=float, default=4.26)
    parser.add_argument("--betas", type=float, nargs="+", default=[1.0, 2.0, 4.0])
    parser.add_argument("--times", type=float, nargs="+", default=[0.25, 1.0, 4.0])
    parser.add_argument("--rate", type=float, default=1.0)
    parser.add_argument("--stages", type=int, default=16)
    parser.add_argument("--output", type=Path, default=Path("results/random_sat_sensitivity.csv"))
    parser.add_argument("--summary-output", type=Path, default=Path("results/random_sat_sensitivity_summary.csv"))
    args = parser.parse_args()
    rows = run_sensitivity(
        n_spins=args.n,
        seeds=args.seeds,
        alpha_2sat=args.alpha_2sat,
        alpha_3sat=args.alpha_3sat,
        betas=args.betas,
        total_times=args.times,
        attempt_rate_per_spin=args.rate,
        stages=args.stages,
    )
    summaries = summarize_sensitivity(rows)
    write_csv(args.output, rows)
    write_csv(args.summary_output, summaries)
    print(f"Sensibilidad: {len(rows)} corridas; {len(summaries)} condiciones")
    print(f"Datos: {args.output}\nResumen: {args.summary_output}")
    for row in summaries:
        print(
            f"k={row['k']} beta={row['beta']:g} tau={row['total_time']:g}: "
            f"SAT {row['n_satisfiable']}/{row['n_instances']}, "
            f"P_sol={row['satisfying_probability_mean']:.4f} "
            f"[IC95 {row['satisfying_probability_t95_low']:.4f}, "
            f"{row['satisfying_probability_t95_high']:.4f}], "
            f"Wd/m={row['dissipated_work_per_clause_mean']:.4f}"
        )


if __name__ == "__main__":
    main()
