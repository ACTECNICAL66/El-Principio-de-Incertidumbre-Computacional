import math
import unittest

from src.theory.entropy_calculations import (
    landauer_minimum_work,
    number_of_undirected_tours,
    shannon_entropy_bits,
    uniform_tour_entropy_bits,
)
from src.theory.lower_bounds import dense_undirected_edge_count


class InformationMetricTests(unittest.TestCase):
    def test_tour_count_and_uniform_entropy_edge_cases(self):
        self.assertEqual(number_of_undirected_tours(1), 1)
        self.assertEqual(number_of_undirected_tours(2), 1)
        self.assertEqual(number_of_undirected_tours(4), 3)
        self.assertEqual(uniform_tour_entropy_bits(2), 0.0)
        self.assertAlmostEqual(uniform_tour_entropy_bits(4), math.log2(3))

    def test_shannon_entropy_requires_distribution(self):
        self.assertEqual(shannon_entropy_bits([0.5, 0.5]), 1.0)
        self.assertEqual(shannon_entropy_bits([1.0, 0.0]), 0.0)
        with self.assertRaises(ValueError):
            shannon_entropy_bits([0.4, 0.4])

    def test_landauer_is_per_explicit_erasure(self):
        expected = 1.380649e-23 * 300 * math.log(2)
        self.assertAlmostEqual(landauer_minimum_work(1), expected)
        self.assertEqual(landauer_minimum_work(0), 0.0)

    def test_dense_representation_edge_count(self):
        self.assertEqual(dense_undirected_edge_count(1), 0)
        self.assertEqual(dense_undirected_edge_count(4), 6)


if __name__ == "__main__":
    unittest.main()
