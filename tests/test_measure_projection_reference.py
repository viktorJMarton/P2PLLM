import unittest

from tools.measure_projection_reference import SHAPES, integer_oracle, measure, modular_projection


class ProjectionReferenceTest(unittest.TestCase):
    def test_signed_non_square_projection(self):
        for project in (integer_oracle, modular_projection):
            self.assertEqual(project([2, -3], [(2, 0, 3), (4, 2, -5)]), [-8, -6, 21])

    def test_exact_on_planned_fixture_suite(self):
        for shape in SHAPES:
            with self.subTest(shape=shape):
                report = measure(*shape)
                self.assertEqual(report["fixtures"], 35)
                self.assertEqual(report["max_integer_error"], 0)
