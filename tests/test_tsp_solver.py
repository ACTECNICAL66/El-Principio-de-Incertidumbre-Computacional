import unittest

from src.experiments.tsp_solver import (
    held_karp,
    heuristic,
    random_euclidean_instance,
    solve,
    tour_cost,
)


class TspSolverTests(unittest.TestCase):
    def test_exact_solver_finds_square_optimum(self):
        matrix = [
            [0, 1, 2, 1],
            [1, 0, 1, 2],
            [2, 1, 0, 1],
            [1, 2, 1, 0],
        ]
        route, cost = held_karp(matrix)
        self.assertEqual(cost, 4)
        self.assertEqual(route[0], 0)
        self.assertEqual(route[0], route[-1])
        self.assertEqual(set(route[:-1]), set(range(4)))
        self.assertEqual(tour_cost(matrix, route), cost)

    def test_exact_solver_supports_asymmetric_costs(self):
        matrix = [
            [0, 2, 9],
            [1, 0, 6],
            [15, 7, 0],
        ]
        route, cost = held_karp(matrix)
        self.assertEqual(cost, 17)
        self.assertEqual(tour_cost(matrix, route), cost)

    def test_heuristic_returns_valid_tour(self):
        matrix = random_euclidean_instance(20, seed=123)
        route, cost = heuristic(matrix)
        self.assertEqual(len(route), 21)
        self.assertEqual(route[0], route[-1])
        self.assertAlmostEqual(tour_cost(matrix, route), cost)

    def test_auto_switches_to_heuristic_above_limit(self):
        matrix = random_euclidean_instance(5)
        _, _, method = solve(matrix, exact_limit=4)
        self.assertIn("heurístico", method)

    def test_single_city(self):
        self.assertEqual(held_karp([[0]]), ([0, 0], 0.0))


if __name__ == "__main__":
    unittest.main()
