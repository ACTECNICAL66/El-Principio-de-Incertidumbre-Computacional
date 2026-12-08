import math
import random
import unittest

from src.experiments.thermodynamic_annealing import (
    IsingInstance,
    frustrated_triangle,
    run_exact_anneal,
    run_exact_anneal_with_budget,
    transition_matrix,
)


class ExactThermodynamicAnnealingTests(unittest.TestCase):
    def test_transition_matrix_is_stochastic_and_detailed_balanced(self):
        instance = frustrated_triangle()
        beta, lam = 1.7, 0.6
        matrix = transition_matrix(instance, beta, lam)
        energies = [instance.energy(state, lam) for state in range(1 << instance.n_spins)]
        for row in matrix:
            self.assertAlmostEqual(sum(row), 1.0, places=12)
            self.assertTrue(all(p >= 0 for p in row))
        for x in range(len(matrix)):
            for y in range(len(matrix)):
                p_x = math.exp(-beta * energies[x])
                p_y = math.exp(-beta * energies[y])
                self.assertAlmostEqual(p_x * matrix[x][y], p_y * matrix[y][x], places=12)

    def test_fixed_budget_is_equal_across_schedule_resolutions(self):
        instance = frustrated_triangle()
        budget = 40
        results = []
        for stages in (2, 8, 32):
            schedule = tuple(index / stages for index in range(stages + 1))
            result = run_exact_anneal_with_budget(instance, 2.0, schedule, budget)
            self.assertEqual(result.total_updates, budget)
            self.assertEqual(sum(result.updates_by_stage), budget)
            self.assertLessEqual(max(result.updates_by_stage) - min(result.updates_by_stage), 1)
            self.assertAlmostEqual(result.first_law_residual, 0.0, delta=1e-10)
            self.assertAlmostEqual(result.jarzynski_residual, 0.0, delta=1e-10)
            results.append(result)
        # Distinct lambda discretizations remain distinct protocols despite an equal update budget.
        self.assertEqual(len({r.lambda_schedule for r in results}), 3)

    def test_zero_update_budget_is_valid_and_reported(self):
        result = run_exact_anneal_with_budget(
            frustrated_triangle(), 1.0, (0.0, 0.5, 1.0), total_updates=0
        )
        self.assertEqual(result.total_updates, 0)
        self.assertEqual(result.updates_by_stage, (0, 0))
        self.assertAlmostEqual(result.success_probability, 1 / 8)

    def test_no_hamiltonian_change_has_zero_thermodynamic_cost(self):
        result = run_exact_anneal(frustrated_triangle(), beta=2.0, lambda_schedule=(0.0, 0.0), updates_per_stage=3)
        self.assertAlmostEqual(result.expected_work, 0.0, places=12)
        self.assertAlmostEqual(result.expected_heat_to_system, 0.0, places=12)
        self.assertAlmostEqual(result.expected_heat_to_bath, 0.0, places=12)
        self.assertAlmostEqual(result.entropy_production_kB, 0.0, places=12)
        self.assertAlmostEqual(result.success_probability, 1 / 8, places=12)

    def test_energy_accounting_and_nonnegative_entropy_production(self):
        result = run_exact_anneal(
            frustrated_triangle(),
            beta=2.0,
            lambda_schedule=(0.0, 0.2, 0.5, 1.0),
            updates_per_stage=5,
        )
        self.assertAlmostEqual(result.first_law_residual, 0.0, places=11)
        self.assertGreaterEqual(result.entropy_production_kB, -1e-11)
        self.assertGreaterEqual(result.success_probability, 0.0)
        self.assertLessEqual(result.success_probability, 1.0)
        self.assertAlmostEqual(result.expected_heat_to_bath, -result.expected_heat_to_system)
        self.assertGreaterEqual(result.final_kl_to_equilibrium_nats, -1e-11)
        self.assertAlmostEqual(
            2.0 * result.expected_dissipated_work,
            result.entropy_production_kB + result.final_kl_to_equilibrium_nats,
            places=11,
        )
        self.assertAlmostEqual(
            result.jarzynski_exponential_work_average,
            result.jarzynski_target,
            places=11,
        )

    def test_success_probability_matches_explicit_matrix_propagation(self):
        instance = frustrated_triangle()
        beta = 1.1
        matrix = transition_matrix(instance, beta, 1.0)
        initial = [1 / 8] * 8
        final = [
            sum(initial[state] * matrix[state][target] for state in range(8))
            for target in range(8)
        ]
        energies = [instance.energy(state) for state in range(8)]
        ground = min(energies)
        exact_success = sum(p for p, energy in zip(final, energies) if math.isclose(energy, ground))
        result = run_exact_anneal(instance, beta, (0.0, 1.0), updates_per_stage=1)
        self.assertAlmostEqual(result.success_probability, exact_success, places=12)

    def test_jarzynski_average_matches_independent_partition_sum(self):
        instance = frustrated_triangle()
        beta = 1.3
        result = run_exact_anneal(instance, beta, (0.0, 1.0), updates_per_stage=4)
        partition_ratio = sum(
            math.exp(-beta * instance.energy(state))
            for state in range(1 << instance.n_spins)
        ) / (1 << instance.n_spins)
        self.assertAlmostEqual(result.jarzynski_exponential_work_average, partition_ratio, places=12)
        self.assertAlmostEqual(result.jarzynski_target, partition_ratio, places=12)

    def test_thermodynamic_inequality_across_temperatures_and_schedules(self):
        instance = frustrated_triangle()
        schedules = ((0.0, 1.0), (0.0, 0.25, 0.5, 0.75, 1.0))
        for beta in (0.2, 1.0, 3.0):
            for schedule in schedules:
                result = run_exact_anneal(instance, beta, schedule, updates_per_stage=2)
                self.assertGreaterEqual(result.entropy_production_kB, -1e-10)
                self.assertGreaterEqual(result.final_kl_to_equilibrium_nats, -1e-10)
                lhs = beta * result.expected_dissipated_work
                rhs = result.entropy_production_kB + result.final_kl_to_equilibrium_nats
                self.assertAlmostEqual(lhs, rhs, places=10)

    def test_seeded_random_small_ising_family_respects_identities(self):
        rng = random.Random(20261208)
        for n_spins in range(1, 6):
            for _ in range(4):
                fields = tuple(rng.uniform(-0.7, 0.7) for _ in range(n_spins))
                couplings = tuple(
                    (i, j, rng.uniform(-1.0, 1.0))
                    for i in range(n_spins)
                    for j in range(i + 1, n_spins)
                    if rng.random() < 0.65
                )
                instance = IsingInstance(fields=fields, couplings=couplings)
                beta = rng.uniform(0.25, 2.5)
                result = run_exact_anneal(
                    instance, beta, (0.0, 0.3, 0.7, 1.0), updates_per_stage=2
                )
                self.assertAlmostEqual(result.first_law_residual, 0.0, delta=1e-10)
                self.assertGreaterEqual(result.entropy_production_kB, -1e-10)
                self.assertGreaterEqual(result.final_kl_to_equilibrium_nats, -1e-10)
                self.assertAlmostEqual(
                    beta * result.expected_dissipated_work,
                    result.entropy_production_kB + result.final_kl_to_equilibrium_nats,
                    delta=1e-10,
                )
                self.assertAlmostEqual(result.jarzynski_residual, 0.0, delta=1e-10)

    def test_dense_transition_matrix_has_a_safe_size_limit(self):
        large = IsingInstance(fields=(0.0,) * 11, couplings=())
        with self.assertRaises(ValueError):
            transition_matrix(large, beta=1.0, lam=1.0)

    def test_exact_propagation_is_deterministic(self):
        kwargs = dict(beta=1.4, lambda_schedule=(0.0, 0.25, 0.5, 1.0), updates_per_stage=2)
        first = run_exact_anneal(frustrated_triangle(), **kwargs)
        second = run_exact_anneal(frustrated_triangle(), **kwargs)
        self.assertEqual(first, second)

    def test_rejects_invalid_protocol(self):
        with self.assertRaises(ValueError):
            run_exact_anneal(frustrated_triangle(), beta=0.0, lambda_schedule=(0.0, 1.0))
        with self.assertRaises(ValueError):
            run_exact_anneal(frustrated_triangle(), beta=1.0, lambda_schedule=(0.1, 1.0))
        with self.assertRaises(ValueError):
            run_exact_anneal(frustrated_triangle(), beta=1.0, lambda_schedule=(0.0, 0.8, 0.5))


if __name__ == "__main__":
    unittest.main()
