import math
import unittest

from src.experiments.finite_time_annealing import run_finite_time_anneal
from src.experiments.qubo_ising import (
    demo_max2sat_formula,
    qubo_to_ising,
    weighted_max2sat_qubo,
)


class QuboIsingTests(unittest.TestCase):
    def setUp(self):
        self.clauses = demo_max2sat_formula()
        self.qubo = weighted_max2sat_qubo(3, self.clauses)
        self.ising, self.offset = qubo_to_ising(self.qubo)

    def test_qubo_energy_is_exact_unsatisfied_clause_weight(self):
        for state in range(8):
            assignment = tuple((state >> i) & 1 for i in range(3))
            direct_penalty = 0.0
            for i, positive_i, j, positive_j, weight in self.clauses:
                literal_i = bool(assignment[i]) if positive_i else not assignment[i]
                literal_j = bool(assignment[j]) if positive_j else not assignment[j]
                if not (literal_i or literal_j):
                    direct_penalty += weight
            self.assertAlmostEqual(self.qubo.energy(assignment), direct_penalty)

    def test_all_literal_polarities_and_repeated_literals(self):
        for positive_i in (False, True):
            for positive_j in (False, True):
                clauses = ((0, positive_i, 1, positive_j, 2.5),)
                qubo = weighted_max2sat_qubo(2, clauses)
                for state in range(4):
                    assignment = tuple((state >> i) & 1 for i in range(2))
                    lit_i = bool(assignment[0]) if positive_i else not assignment[0]
                    lit_j = bool(assignment[1]) if positive_j else not assignment[1]
                    expected = 0.0 if lit_i or lit_j else 2.5
                    self.assertAlmostEqual(qubo.energy(assignment), expected)
        for positive in (False, True):
            qubo = weighted_max2sat_qubo(1, ((0, positive, 0, positive, 3.0),))
            for bit in (0, 1):
                literal = bool(bit) if positive else not bit
                self.assertAlmostEqual(qubo.energy((bit,)), 0.0 if literal else 3.0)

    def test_ising_mapping_matches_qubo_for_every_assignment(self):
        for state in range(8):
            self.assertAlmostEqual(
                self.qubo.energy_from_state(state),
                self.ising.energy(state) + self.offset,
                places=12,
            )

    def test_demo_sat_has_unique_solution(self):
        energies = [self.qubo.energy_from_state(state) for state in range(8)]
        minimum = min(energies)
        solutions = [state for state, energy in enumerate(energies) if math.isclose(energy, minimum)]
        self.assertEqual(minimum, 0.0)
        self.assertEqual(solutions, [5])  # bit order (x1,x2,x3) = (1,0,1)

    def test_finite_time_ising_reports_sat_ground_state_probability(self):
        result = run_finite_time_anneal(
            self.ising,
            beta=2.5,
            lambda_schedule=(0.0, 0.25, 0.5, 0.75, 1.0),
            segment_durations=(0.5, 0.5, 0.5, 0.5),
            attempt_rate_per_spin=2.0,
            energy_offset=self.offset,
        )
        self.assertGreaterEqual(result.success_probability, 0.0)
        self.assertLessEqual(result.success_probability, 1.0)
        self.assertGreaterEqual(result.expected_objective_energy_final + self.offset, -1e-12)
        self.assertGreater(result.equilibrium_success_probability, 0.0)
        self.assertAlmostEqual(result.first_law_residual, 0.0, delta=1e-10)
        self.assertAlmostEqual(result.jarzynski_residual, 0.0, delta=1e-9)

    def test_constant_offset_changes_work_gauge_not_dissipation(self):
        common = dict(
            instance=self.ising,
            beta=1.7,
            lambda_schedule=(0.0, 0.4, 1.0),
            segment_durations=(0.2, 0.3),
            attempt_rate_per_spin=1.5,
        )
        no_offset = run_finite_time_anneal(**common, energy_offset=0.0)
        offset = 0.75
        shifted = run_finite_time_anneal(**common, energy_offset=offset)
        self.assertAlmostEqual(shifted.expected_work - no_offset.expected_work, offset)
        self.assertAlmostEqual(
            shifted.equilibrium_free_energy_change - no_offset.equilibrium_free_energy_change,
            offset,
        )
        self.assertAlmostEqual(shifted.expected_dissipated_work, no_offset.expected_dissipated_work)
        self.assertAlmostEqual(shifted.entropy_production_kB, no_offset.entropy_production_kB)
        self.assertAlmostEqual(shifted.success_probability, no_offset.success_probability)
        gauge_factor = math.exp(-common["beta"] * offset)
        self.assertAlmostEqual(
            shifted.jarzynski_exponential_work_average,
            no_offset.jarzynski_exponential_work_average * gauge_factor,
        )
        self.assertAlmostEqual(shifted.jarzynski_residual, 0.0, delta=1e-10)


if __name__ == "__main__":
    unittest.main()
