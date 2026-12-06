"""Public synthetic projection contract boundary and arithmetic tests."""
from fractions import Fraction
import unittest

from tools import measure_projection_reference as ref
from tools import projection_public_contract as codec


class ProjectionPublicContractTests(unittest.TestCase):
    def setUp(self):
        self.depth, self.width = ref.SHAPES[0]
        self.x = [0] * self.depth
        self.w = [[0] * self.width for _ in range(self.depth)]

    def test_signed_extremes_roundtrip_without_truncation(self):
        limit = codec.bound(self.depth, self.width)
        residues = [0, 1, ref.MODULUS - 1, limit, ref.MODULUS - limit] + [0] * (self.width - 5)
        signed, scaled = codec.decode_owner_output(residues, self.depth, self.width)
        self.assertEqual(signed[:5], (0, 1, -1, limit, -limit))
        self.assertEqual(scaled[:5], tuple(Fraction(v, 16_384) for v in signed[:5]))

    def test_wrong_shapes_and_ambiguous_modulus_rejected(self):
        for depth, width in ((64, 512), (0, 128), (256, -1)):
            with self.assertRaises(ValueError):
                codec.bound(depth, width)
        for modulus in (0, 2 * self.depth * 127**2):
            with self.assertRaises(ValueError):
                codec.bound(self.depth, self.width, modulus)
        with self.assertRaises(ValueError):
            codec.encode_public_inputs(self.x, self.w[:-1], self.depth, self.width)
        self.w[0].pop()
        with self.assertRaises(ValueError):
            codec.encode_public_inputs(self.x, self.w, self.depth, self.width)

    def test_rejects_input_values_without_coercions(self):
        for value in (True, 1.0, "7", -128, 128):
            self.x[0] = value
            with self.subTest(value=value), self.assertRaises(ValueError):
                codec.encode_public_inputs(self.x, self.w, self.depth, self.width)
        self.x[0] = -127
        self.w[0][0] = -1
        x, w = codec.encode_public_inputs(self.x, self.w, self.depth, self.width)
        self.assertEqual((x[0], w[0][0]), (ref.MODULUS - 127, ref.MODULUS - 1))

    def test_owner_rejects_out_of_domain_reconstruction(self):
        residue = [0] * self.width
        for value in (-1, ref.MODULUS, codec.bound(self.depth, self.width) + 1,
                      ref.MODULUS - codec.bound(self.depth, self.width) - 1, False, 0.0):
            residue[0] = value
            with self.subTest(value=value), self.assertRaises(ValueError):
                codec.decode_owner_output(residue, self.depth, self.width)
        with self.assertRaises(ValueError):
            codec.decode_owner_output(residue[:-1], self.depth, self.width)


if __name__ == "__main__":
    unittest.main()
