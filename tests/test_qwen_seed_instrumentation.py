"""Small runtime-input/causal-select check; no Qwen weights are needed."""
import importlib.util
import unittest

from tools import qwen_full_seed_intervention as seed


@unittest.skipUnless(importlib.util.find_spec("torch"), "Pinned export runtime not installed")
class SeedInstrumentationTests(unittest.TestCase):
    def test_select_leaves_unaffected_positions_bitwise_equal(self):
        import torch

        class Branch(torch.nn.Module):
            def forward(self, x):
                return x * 0.01

        class Block(torch.nn.Module):
            def __init__(self):
                super().__init__()
                self.attention = Branch()
                self.feed_forward = Branch()

            def forward(self, x):
                a = x + self.attention(x)
                return a + self.feed_forward(a)

        class Toy(torch.nn.Module):
            def __init__(self):
                super().__init__()
                self.layers = torch.nn.ModuleList(Block() for _ in range(28))
                self.tok_embeddings = torch.nn.Embedding(10, seed.WIDTH)

            def forward(self, tokens):
                x = self.tok_embeddings(tokens)
                for block in self.layers:
                    x = block(x)
                return x

        with torch.no_grad():
            tokens = torch.tensor([[1, 2, 3, 4, 5]])
            graph = torch.export.export(Toy().eval(), (tokens,), strict=True)
            unmodified = graph.module()(tokens)
            instrumented = seed.instrument(torch, graph, tokens)
            executable = instrumented.module()
            mask = torch.zeros((1, seed.LENGTH, 1), dtype=torch.bool)
            patch = torch.ones(seed.SHAPE)
            original = executable(tokens, patch, mask)
            self.assertTrue(seed.equal(torch, unmodified, original[0]))
            mask[:, seed.TARGET] = True
            changed = executable(tokens, patch, mask)
            self.assertTrue(seed.equal(torch, changed[1], original[1]))
            self.assertTrue(seed.equal(torch, changed[2], torch.where(mask, patch, original[1])))
            self.assertTrue(seed.equal(torch, original[0][:, :seed.TARGET], changed[0][:, :seed.TARGET]))
            self.assertFalse(seed.equal(torch, original[0], changed[0]))
            self.assertEqual(len(instrumented.graph_signature.user_inputs), 3)


if __name__ == "__main__":
    unittest.main()
