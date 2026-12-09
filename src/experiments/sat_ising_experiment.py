"""Connect a tiny satisfiable Max-2-SAT instance to finite-time Ising dynamics."""

from __future__ import annotations

import argparse
import csv
import json
import math
from pathlib import Path

from src.experiments.finite_time_annealing import run_finite_time_anneal
from src.experiments.qubo_ising import (
    demo_max2sat_formula,
    qubo_to_ising,
    weighted_max2sat_qubo,
)


def run_demo(beta=2.5, total_time=2.0, attempt_rate=2.0, stages=(2, 4, 8, 16, 64)):
    clauses = demo_max2sat_formula()
    qubo = weighted_max2sat_qubo(3, clauses)
    ising, energy_offset = qubo_to_ising(qubo)
    values = [qubo.energy_from_state(state) for state in range(1 << qubo.n_variables)]
    ground_energy = min(values)
    satisfying_assignments = sum(math.isclose(value, 0.0, abs_tol=1e-12) for value in values)
    if not math.isclose(ground_energy, 0.0, abs_tol=1e-12) or satisfying_assignments == 0:
        raise AssertionError("La instancia demo debía ser satisfacible con energía QUBO mínima cero")

    metadata = {
        "encoding": "weighted Max-2-SAT unsatisfied-clause penalties",
        "variable_order": ["x1", "x2", "x3"],
        "clauses": [
            "x1 OR x1",
            "NOT x2 OR NOT x2",
            "x3 OR x3",
            "x1 OR x2",
            "NOT x2 OR x3",
        ],
        "qubo_offset": qubo.offset,
        "qubo_linear": qubo.linear,
        "qubo_quadratic": qubo.quadratic,
        "ising_fields": ising.fields,
        "ising_couplings": ising.couplings,
        "ising_energy_offset": energy_offset,
        "minimum_qubo_energy": ground_energy,
        "number_of_satisfying_assignments": satisfying_assignments,
        "beta": beta,
        "total_time": total_time,
        "attempt_rate_per_spin": attempt_rate,
    }

    results = []
    for n_stages in stages:
        if n_stages < 1:
            raise ValueError("Cada número de etapas debe ser positivo")
        schedule = tuple(i / n_stages for i in range(n_stages + 1))
        durations = (total_time / n_stages,) * n_stages
        result = run_finite_time_anneal(
            ising,
            beta=beta,
            lambda_schedule=schedule,
            segment_durations=durations,
            attempt_rate_per_spin=attempt_rate,
            energy_offset=energy_offset,
        )
        results.append((n_stages, result))
    return metadata, results


def main() -> None:
    parser = argparse.ArgumentParser(description="2-SAT a QUBO/Ising y anneal Glauber de tiempo finito")
    parser.add_argument("--beta", type=float, default=2.5)
    parser.add_argument("--time", type=float, default=2.0)
    parser.add_argument("--rate", type=float, default=2.0, help="tasa de intento por spin")
    parser.add_argument("--stages", type=int, nargs="+", default=[2, 4, 8, 16, 64])
    parser.add_argument("--output", default="results/finite_time_2sat_demo.csv")
    args = parser.parse_args()
    if not math.isfinite(args.beta) or args.beta <= 0:
        parser.error("--beta debe ser finito y positivo")
    if not math.isfinite(args.time) or args.time <= 0:
        parser.error("--time debe ser finito y positivo")
    if not math.isfinite(args.rate) or args.rate <= 0:
        parser.error("--rate debe ser finito y positivo")
    if any(stage < 1 for stage in args.stages):
        parser.error("--stages solo acepta enteros positivos")

    metadata, results = run_demo(args.beta, args.time, args.rate, tuple(args.stages))
    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    fields = [
        "n_variables", "n_clauses", "beta", "total_time", "attempt_rate_per_spin",
        "stages", "satisfying_assignments", "qubo_ground_energy", "ground_state_probability",
        "equilibrium_ground_probability", "expected_qubo_energy", "qubo_energy_gap",
        "expected_work", "dissipated_work", "heat_to_bath", "entropy_production_kB", "final_kl_nats", "first_law_residual",
        "jarzynski_residual", "metadata_json",
    ]
    with output.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields)
        writer.writeheader()
        for n_stages, result in results:
            writer.writerow({
                "n_variables": 3,
                "n_clauses": len(metadata["clauses"]),
                "beta": args.beta,
                "total_time": result.total_time,
                "attempt_rate_per_spin": args.rate,
                "stages": n_stages,
                "satisfying_assignments": metadata["number_of_satisfying_assignments"],
                "qubo_ground_energy": metadata["minimum_qubo_energy"],
                "ground_state_probability": result.success_probability,
                "equilibrium_ground_probability": result.equilibrium_success_probability,
                "expected_qubo_energy": result.expected_objective_energy_final + metadata["ising_energy_offset"],
                "qubo_energy_gap": result.expected_objective_energy_final + metadata["ising_energy_offset"] - metadata["minimum_qubo_energy"],
                "expected_work": result.expected_work,
                "dissipated_work": result.expected_dissipated_work,
                "heat_to_bath": result.expected_heat_to_bath,
                "entropy_production_kB": result.entropy_production_kB,
                "final_kl_nats": result.final_kl_to_equilibrium_nats,
                "first_law_residual": result.first_law_residual,
                "jarzynski_residual": result.jarzynski_residual,
                "metadata_json": json.dumps(metadata, sort_keys=True, separators=(",", ":")),
            })

    print("Satisfiable 2-SAT -> QUBO -> Ising; exact finite-state Glauber propagation")
    print("This is a 3-variable demonstration, not evidence of scaling or a hardware measurement.")
    print(f"Solutions: {metadata['number_of_satisfying_assignments']}; QUBO ground energy: {metadata['minimum_qubo_energy']}")
    print(f"CSV: {output}")
    for n_stages, result in results:
        print(
            f"stages={n_stages:3d} | time={result.total_time:.4f} | "
            f"P(solution)={result.success_probability:.7f} | "
            f"mean QUBO gap={result.expected_objective_energy_final + metadata['ising_energy_offset'] - metadata['minimum_qubo_energy']:.7g} | "
            f"Sigma/kB={result.entropy_production_kB:.7g} | "
            f"W_diss={result.expected_dissipated_work:.7g} | "
            f"residuals=({result.first_law_residual:.2e}, {result.jarzynski_residual:.2e})"
        )


if __name__ == "__main__":
    main()
