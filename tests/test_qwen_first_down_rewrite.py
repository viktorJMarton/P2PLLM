"""Verify the FX replacement and exact pre-expanded constant on a tiny graph."""
import importlib.util
import unittest

_PINNED_TOOLS_PRESENT = all(importlib.util.find_spec(x) for x in ("torch", "torchao", "executorch"))


@unittest.skipUnless(_PINNED_TOOLS_PRESENT, "Pinned export runtime not installed")
class FirstDownRewriteTests(unittest.TestCase):
    def test_exact_fp32_weight_and_linear_output_are_retained(self):
        import torch
        from tools import qwen_full_first_down_fp32 as task
        from torchao.quantization import Int8DynamicActivationIntxWeightConfig, quantize_
        from torchao.quantization.granularity import PerGroup
        from torchao.utils import unwrap_tensor_subclass

        class FF(torch.nn.Module):
            def __init__(self):
                super().__init__()
                self.w2 = torch.nn.Linear(3072, 1024, bias=False)

            def forward(self, x):
                return self.w2(x * 0.75)
        class Layer(torch.nn.Module):
            def __init__(self):
                super().__init__()
                self.feed_forward = FF()

            def forward(self, x):
                return self.feed_forward(x)
        class Toy(torch.nn.Module):
            def __init__(self):
                super().__init__()
                self.layers = torch.nn.ModuleList([Layer()])

            def forward(self, x):
                return self.layers[0](x)

        with torch.no_grad():
            model = Toy().eval()
            quantize_(model, Int8DynamicActivationIntxWeightConfig(
                weight_dtype=torch.int4, weight_granularity=PerGroup(128),
                intx_choose_qparams_algorithm="hqq_scale_only"))
            unwrap_tensor_subclass(model)
            x = torch.linspace(-1, 1, 5 * 3072).reshape(1, 5, 3072)
            ep = torch.export.export(model, (x,), strict=True)
            stats = {}
            compact, w = task.rewrite(torch, ep, stats)
            self.assertEqual(compact.graph_signature.user_inputs, ('x',))
            self.assertTrue(torch.equal(compact.module()(x), torch.nn.functional.linear(x * 0.75, w)))
            from executorch.exir import to_edge
            prog = to_edge(compact).to_executorch()
            fp32 = w.numpy().tobytes()
            self.assertTrue(any(len(b.storage) == stats["expanded_weight_bytes"] and bytes(b.storage) == fp32
                                for b in prog._emitter_output.program.constant_buffer))
