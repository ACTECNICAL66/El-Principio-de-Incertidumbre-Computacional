import unittest

from src.experiments.cnf_landscape import CNFInstance, random_k_sat
from src.experiments.compare_random_sat import compare_instances, run_sweep, summarize_rows
from src.experiments.sat_solver_baseline import solve_dpll
from src.experiments.random_sat_sensitivity import run_sensitivity, summarize_sensitivity
from src.experiments.finite_time_annealing import glauber_generator, run_finite_time_anneal


class CNFLandscapeTests(unittest.TestCase):
    def test_clause_energy_and_enumeration(self):
        # (x0 OR not x1) AND (not x0 OR x2)
        instance = CNFInstance(3, (
            ((0, True), (1, False)),
            ((0, False), (2, True)),
        ))
        direct = []
        for state in range(8):
            assignment = [bool((state >> i) & 1) for i in range(3)]
            expected = int(not (assignment[0] or not assignment[1]))
            expected += int(not (not assignment[0] or assignment[2]))
            self.assertEqual(instance.unsatisfied_count(state), expected)
            self.assertEqual(instance.energy(state, 0.7), 0.7 * expected)
            if expected == 0:
                direct.append(state)
        self.assertEqual(instance.satisfying_states(), tuple(direct))
        self.assertTrue(instance.is_satisfiable())

    def test_random_generation_is_reproducible_and_has_distinct_literals(self):
        a = random_k_sat(8, 3, 4.26, seed=31)
        b = random_k_sat(8, 3, 4.26, seed=31)
        self.assertEqual(a, b)
        self.assertEqual(a.n_clauses, round(4.26 * 8))
        self.assertTrue(all(len({i for i, _ in clause}) == 3 for clause in a.clauses))

    def test_glauber_protocol_preserves_thermodynamic_identities_for_cnf(self):
        instance = random_k_sat(5, 2, 0.6, seed=7)
        result = run_finite_time_anneal(
            instance, beta=1.4, lambda_schedule=(0, 0.5, 1),
            segment_durations=(0.15, 0.15), attempt_rate_per_spin=1.2,
        )
        sat_probability = sum(
            result.final_state_probabilities[s] for s in instance.satisfying_states()
        )
        self.assertAlmostEqual(result.success_probability, sat_probability, places=12)
        self.assertAlmostEqual(result.first_law_residual, 0.0, delta=1e-10)
        self.assertAlmostEqual(result.jarzynski_residual, 0.0, delta=1e-9)
        self.assertGreaterEqual(result.entropy_production_kB, -1e-10)

    def test_matched_comparison_is_reproducible_and_records_formula(self):
        kwargs = dict(
            n_spins=4, seeds=(11, 13), alpha_2sat=0.5, alpha_3sat=4.26,
            beta=1.2, total_time=0.2, attempt_rate_per_spin=0.8, stages=2,
        )
        rows = compare_instances(**kwargs)
        repeated = compare_instances(**kwargs)
        for row, other in zip(rows, repeated):
            self.assertEqual(
                {key: value for key, value in row.items() if key != "dpll_elapsed_seconds"},
                {key: value for key, value in other.items() if key != "dpll_elapsed_seconds"},
            )
        self.assertEqual([row["k"] for row in rows], [2, 2, 3, 3])
        self.assertEqual({row["total_time"] for row in rows}, {0.2})
        self.assertEqual({row["beta"] for row in rows}, {1.2})
        self.assertEqual({row["attempt_rate_per_spin"] for row in rows}, {0.8})
        self.assertTrue(all(row["clauses_json"] for row in rows))
        self.assertTrue(all(0 <= row["satisfying_probability"] <= 1 for row in rows))
        self.assertTrue(all(abs(row["first_law_residual"]) < 1e-9 for row in rows))

    def test_timed_propagator_limit_exceeds_dense_diagnostic_limit(self):
        instance = CNFInstance(9, (((0, True), (1, False)),))
        result = run_finite_time_anneal(
            instance, beta=1.0, lambda_schedule=(0, 1),
            segment_durations=(0.001,), attempt_rate_per_spin=1.0,
        )
        self.assertAlmostEqual(sum(result.final_state_probabilities), 1.0)
        with self.assertRaises(ValueError):
            glauber_generator(instance, beta=1.0, lam=1.0, attempt_rate_per_spin=1.0)
        too_large = CNFInstance(11, (((0, True), (1, False)),))
        with self.assertRaises(ValueError):
            run_finite_time_anneal(
                too_large, beta=1.0, lambda_schedule=(0, 1),
                segment_durations=(0.001,), attempt_rate_per_spin=1.0,
            )

    def test_dpll_baseline_agrees_with_exact_enumeration(self):
        for n in (3, 4, 6):
            for k, alpha in ((2, 0.9), (3, 4.7)):
                for seed in range(20):
                    instance = random_k_sat(n, k, alpha, seed)
                    result = solve_dpll(instance)
                    self.assertEqual(result.satisfiable, instance.is_satisfiable())
                    self.assertGreaterEqual(result.decisions, 0)
                    self.assertGreaterEqual(result.unit_propagations, 0)
                    self.assertGreaterEqual(result.conflicts, 0)
                    self.assertGreaterEqual(result.elapsed_seconds, 0.0)

    def test_sweep_adds_size_density_and_uncertainty_summaries(self):
        rows = run_sweep(
            sizes=(4, 6), seeds=(2, 5, 8),
            alpha_2sat_values=(0.5, 0.9), alpha_3sat_values=(3.8, 4.26, 4.7),
            beta=1.2, total_time=0.1, stages=2,
        )
        self.assertEqual(len(rows), (2 * 2 + 3 * 2) * 3)
        self.assertEqual(len({row["instance_seed"] for row in rows}), len(rows))
        summaries = summarize_rows(rows)
        self.assertEqual(len(summaries), 2 * (2 + 3))
        for summary in summaries:
            self.assertEqual(summary["n_instances"], 3)
            self.assertLessEqual(
                summary["satisfiable_fraction_wilson95_low"], summary["satisfiable_fraction"]
            )
            self.assertGreaterEqual(
                summary["satisfiable_fraction_wilson95_high"], summary["satisfiable_fraction"]
            )
            self.assertLessEqual(
                summary["satisfying_probability_t95_low"], summary["satisfying_probability_mean"]
            )
            self.assertGreaterEqual(
                summary["satisfying_probability_t95_high"], summary["satisfying_probability_mean"]
            )
            for row in rows:
                if row["n_spins"] == summary["n_spins"] and row["k"] == summary["k"] and row["alpha_requested"] == summary["alpha_requested"]:
                    self.assertAlmostEqual(
                        row["expected_work_per_clause"], row["expected_work"] / row["n_clauses"]
                    )

    def test_sensitivity_reuses_same_formulas_across_beta_and_time(self):
        rows = run_sensitivity(
            n_spins=4, seeds=(3, 7), alpha_2sat=0.5, alpha_3sat=4.26,
            betas=(1.0, 2.0), total_times=(0.2, 1.0), stages=2,
        )
        self.assertEqual(len(rows), 2 * 2 * 2 * 2)
        groups_by_formula = {}
        for row in rows:
            key = (row["k"], row["seed"])
            groups_by_formula.setdefault(key, set()).add((row["instance_seed"], row["clauses_json"]))
        self.assertTrue(all(len(values) == 1 for values in groups_by_formula.values()))
        summaries = summarize_sensitivity(rows)
        self.assertEqual(len(summaries), 2 * 2 * 2)
        for summary in summaries:
            self.assertEqual(summary["n_instances"], 2)
            self.assertLessEqual(
                summary["satisfying_probability_t95_low"], summary["satisfying_probability_mean"]
            )
            self.assertGreaterEqual(
                summary["satisfying_probability_t95_high"], summary["satisfying_probability_mean"]
            )
            self.assertAlmostEqual(summary["alpha_realized"], summary["n_clauses"] / 4)
            if summary["beta"] == 2.0 and summary["total_time"] == 1.0:
                self.assertAlmostEqual(
                    summary["paired_delta_satisfying_probability_vs_beta2_time1_mean"], 0.0
                )
            else:
                self.assertIsNotNone(summary["paired_delta_satisfying_probability_vs_beta2_time1_mean"])

    def test_rejects_nonuniform_clause_width_and_invalid_variables(self):
        with self.assertRaises(ValueError):
            CNFInstance(3, (((0, True), (1, False)), ((0, True), (1, True), (2, False))))
        with self.assertRaises(ValueError):
            CNFInstance(2, (((0, True), (2, False)),))
        with self.assertRaises(ValueError):
            random_k_sat(2, 3, 4.26, seed=0)


if __name__ == "__main__":
    unittest.main()
