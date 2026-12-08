import math
import unittest

from src.experiments.finite_time_annealing import (
    glauber_generator,
    run_finite_time_anneal,
)
from src.experiments.thermodynamic_annealing import IsingInstance, frustrated_triangle


class FiniteTimeAnnealingTests(unittest.TestCase):
    def test_glauber_generator_conserves_probability_and_detailed_balance(self):
        instance = frustrated_triangle()
        beta, lam, rate = 1.6, 0.45, 2.3
        generator = glauber_generator(instance, beta, lam, rate)
        energies = [instance.energy(state, lam) for state in range(8)]
        for x, row in enumerate(generator):
            self.assertAlmostEqual(sum(row), 0.0, places=12)
            self.assertTrue(all(value >= 0 for y, value in enumerate(row) if y != x))
            self.assertLessEqual(row[x], 0.0)
        for x in range(8):
            for y in range(8):
                if x != y:
                    p_x = math.exp(-beta * energies[x])
                    p_y = math.exp(-beta * energies[y])
                    self.assertAlmostEqual(p_x * generator[x][y], p_y * generator[y][x], places=12)

    def test_finite_time_protocol_obeys_balances_and_jarzynski(self):
        result = run_finite_time_anneal(
            frustrated_triangle(),
            beta=1.8,
            lambda_schedule=(0.0, 0.25, 0.5, 0.75, 1.0),
            segment_durations=(0.1, 0.1, 0.1, 0.1),
            attempt_rate_per_spin=3.0,
        )
        self.assertAlmostEqual(result.total_time, 0.4)
        self.assertAlmostEqual(result.first_law_residual, 0.0, delta=1e-10)
        self.assertGreaterEqual(result.entropy_production_kB, -1e-10)
        self.assertGreaterEqual(result.final_kl_to_equilibrium_nats, -1e-10)
        self.assertAlmostEqual(
            result.beta * result.expected_dissipated_work,
            result.entropy_production_kB + result.final_kl_to_equilibrium_nats,
            delta=1e-10,
        )
        self.assertAlmostEqual(result.jarzynski_residual, 0.0, delta=1e-10)

    def test_one_spin_matches_analytic_two_state_ctmc(self):
        instance = IsingInstance(fields=(0.5,), couplings=())
        beta, rate, duration = 1.1, 2.0, 0.4
        plus_to_minus = rate / (1 + math.exp(2 * beta * 0.5))
        minus_to_plus = rate / (1 + math.exp(-2 * beta * 0.5))
        equilibrium_plus = 1 / (1 + math.exp(-2 * beta * 0.5))
        expected_plus = equilibrium_plus + (0.5 - equilibrium_plus) * math.exp(
            -(plus_to_minus + minus_to_plus) * duration
        )
        result = run_finite_time_anneal(
            instance, beta, (0.0, 1.0), (duration,), rate
        )
        self.assertAlmostEqual(result.success_probability, expected_plus, places=12)

    def test_long_fixed_control_relaxes_toward_gibbs_equilibrium(self):
        instance = frustrated_triangle()
        result = run_finite_time_anneal(
            instance,
            beta=1.5,
            lambda_schedule=(0.0, 1.0),
            segment_durations=(80.0,),
            attempt_rate_per_spin=1.0,
        )
        self.assertAlmostEqual(
            result.success_probability,
            result.equilibrium_success_probability,
            delta=1e-8,
        )

    def test_staircase_ramp_converges_when_refined_at_fixed_time(self):
        instance = frustrated_triangle()
        beta, total_time, rate = 1.2, 0.7, 1.4
        results = []
        for stages in (2, 4, 8, 16, 64):
            schedule = tuple(i / stages for i in range(stages + 1))
            durations = (total_time / stages,) * stages
            results.append(run_finite_time_anneal(instance, beta, schedule, durations, rate))
        coarse_error = abs(results[0].expected_work - results[-1].expected_work)
        fine_error = abs(results[-2].expected_work - results[-1].expected_work)
        self.assertLess(fine_error, coarse_error)
        for result in results:
            self.assertAlmostEqual(result.total_time, total_time)
            self.assertAlmostEqual(result.first_law_residual, 0.0, delta=1e-9)
            self.assertAlmostEqual(result.jarzynski_residual, 0.0, delta=1e-9)

    def test_rejects_wrong_duration_count_and_invalid_rates(self):
        instance = IsingInstance(fields=(0.0,), couplings=())
        with self.assertRaises(ValueError):
            run_finite_time_anneal(instance, 1.0, (0.0, 1.0), (), 1.0)
        with self.assertRaises(ValueError):
            run_finite_time_anneal(instance, 1.0, (0.0, 1.0), (1.0,), 0.0)


if __name__ == "__main__":
    unittest.main()
