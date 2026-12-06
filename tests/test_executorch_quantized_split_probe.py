import unittest

from tools import executorch_quantized_split_probe as probe


def packed_metadata():
    activation = dict(tensor_value=dict(id_out=1, datatype="xnn_datatype_qdint8",
                                        dims=[probe.ROWS, probe.WIDTH]),
                      quant_params_type="PerTokenDynamicQuant")
    weight = dict(tensor_value=dict(id_out=2, datatype="xnn_datatype_qbint4",
                                    dims=[probe.OUTPUTS, probe.WIDTH], constant_buffer_idx=1),
                  quant_params_type="PerChannelGroupQuant",
                  quant_params=dict(channel_dim=0, group_size=probe.GROUP, num_scales=8, scale_buffer_idx=2))
    return dict(xnodes=[dict(xnode_union_type="XNNConvert", xnode_union={"output_id": 1}),
                        dict(xnode_union_type="XNNFullyConnected", xnode_union={"input1_id": 1, "filter_id": 2})],
                xvalues=[dict(xvalue_union=v) for v in (activation, weight)],
                constant_data=[{}, dict(size=512, named_key="weight"), dict(size=16, named_key="scales")])


class QuantizedSplitPlanTests(unittest.TestCase):
    def test_packed_types_sizes_and_locations_are_bound(self):
        m = probe.verify_metadata(packed_metadata(), {"weight", "scales"})
        self.assertEqual((m["activation"], m["packed_weight"]), ("xnn_datatype_qdint8", "xnn_datatype_qbint4"))
        self.assertEqual((m["group_size"], m["scale_count"], m["packed_weight_bytes"], m["scale_bytes"]),
                         (128, 8, 512, 16))

    def test_quant_tag_alone_is_not_sufficient(self):
        m = packed_metadata()
        m["constant_data"][1]["size"] *= 2
        with self.assertRaises(probe.ProbeError):
            probe.verify_metadata(m, {"weight", "scales"})
        with self.assertRaises(probe.ProbeError):
            probe.verify_metadata(packed_metadata(), {"weight"})

    def test_fp32_or_missing_dynamic_branch_is_rejected(self):
        m = packed_metadata()
        m["xvalues"][0]["xvalue_union"]["tensor_value"]["datatype"] = "xnn_datatype_fp32"
        with self.assertRaises(probe.ProbeError):
            probe.verify_metadata(m, {"weight", "scales"})
