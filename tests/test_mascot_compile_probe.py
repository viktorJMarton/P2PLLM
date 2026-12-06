import unittest

from tools import mascot_compile_probe as probe


def assembly():
    inputs = ", ".join(f"0, s{i}, 0" for i in range(probe.DEPTH))
    return [
        f"inputmixed {probe.DEPTH * 3}, {inputs}",
        *[f"vmulm {probe.WIDTH}, s0(128), s1(128), c1(128)" for _ in range(probe.DEPTH)],
        f"privateoutput 4, {probe.WIDTH}, 0, c1(128), s0(128)",
        "check",
        "cond_print_str c0, 0",
        "cond_print_plain c0, c1(128), c3(128)",
    ]


class CompileProbeTests(unittest.TestCase):
    def test_source_has_only_bound_public_weights_and_owner_ops(self):
        weights = probe.matrix()
        self.assertEqual(len(weights), probe.DEPTH)
        self.assertTrue(all(len(row) == probe.WIDTH for row in weights))
        self.assertIn(f"weights = {weights!r}", probe.source())
        self.assertIn("get_input_from(0)", probe.source())
        self.assertIn("result = accumulator.reveal_to(0)\ncheck_point()\nprint_ln_to(0", probe.source())
        self.assertNotIn(".reveal()", probe.source())

    def test_records_only_compiler_facts(self):
        receipt = probe.inspect_assembly(assembly())
        self.assertEqual(receipt["owner_input_scalars"], 64)
        self.assertEqual(receipt["private_output_width"], 128)
        self.assertEqual(receipt["private_output_player_operand"], 0)

    def test_rejects_wrong_owner_inputs_outputs_and_plaintext_open_opcode(self):
        wrong_input = assembly()
        wrong_input[0] = wrong_input[0].replace("s0, 0", "s0, 1", 1)
        wrong_output = assembly()
        wrong_output[-4] = "privateoutput 4, 128, 1, c1(128), s0(128)"
        for lines in (wrong_input, wrong_output, ["asm_open", *assembly()]):
            with self.assertRaises(ValueError):
                probe.inspect_assembly(lines)

    def test_rejects_missing_or_misordered_check_and_extra_plain_print(self):
        good = assembly()
        for lines in ([x for x in good if x != "check"],
                      [*good[:-3], *good[-2:], "check"],
                      [*good, good[-1]]):
            with self.assertRaises(ValueError):
                probe.inspect_assembly(lines)
