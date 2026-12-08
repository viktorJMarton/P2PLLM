"""Static inventory for the exact archived Android Qwen build, not a PTE loader."""

import argparse
from collections import Counter, defaultdict
from hashlib import file_digest
from importlib.metadata import PackageNotFoundError, version
import json
import mmap
from pathlib import Path
import struct
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
SCHEMAS = {
    "schema/program.fbs": "da7b809b497abea70e813cb23f39e46b6c76e2501d66ef3e91d4f9e1c9cfd62f",
    "schema/scalar_type.fbs": "a4c83c25ee7da8eedf61f04fe3df979e5866035763f0ee8d3ed68463e3baad8f",
    "backends/xnnpack/serialization/schema.fbs":
        "a4dca505a91b7c9ff690d0f58d5f2a49dc044a44d9261743fc32331eb644102d",
}
XNN_COMPILER = "5e2c6650bfe96c6ae05d87bc4926376d06697993f9921d6699d447bb2326f70f"
FLATC = "e4bbd573da16ee5dd5ba35f352f26af517457bab8ce7fe4a0880980143d081a2"
NODE_APIS = {
    "XNNMultiply": "xnn_define_binary",
    "XNNAdd": "xnn_define_binary",
    "XNNConvert": "xnn_define_convert",
    "XNNFullyConnected": "xnn_define_fully_connected",
    "XNNReciprocalSquareRoot": "xnn_define_unary",
    "XNNNegate": "xnn_define_unary",
    "XNNConcatenate2": "xnn_define_concatenate2",
    "XNNSigmoid": "xnn_define_unary",
}


def require(condition, label):
    if not condition:
        raise ValueError(label)


def digest(path, expected, size=None):
    require(path.is_file() and not path.is_symlink(), "invalid pinned input")
    with path.open("rb") as file:
        count = file.seek(0, 2)
        file.seek(0)
        require(size is None or count == size, "pinned input size mismatch")
        sha = file_digest(file, "sha256").hexdigest()
    require(sha == expected, "pinned input digest mismatch")
    return {"bytes": count, "sha256": sha}


def schema_classes(source, flatc, directory):
    for relative, expected in SCHEMAS.items():
        path = source / relative
        digest(path, expected)
        target = directory / ("xnnpack.fbs" if relative.endswith("/serialization/schema.fbs") else path.name)
        target.write_bytes(path.read_bytes())
        digest(target, expected)
    subprocess.run([str(flatc.resolve()), "--python", "-o", str(directory),
                    *[str(directory / name) for name in ("program.fbs", "scalar_type.fbs", "xnnpack.fbs")]],
                   check=True, timeout=30, stdout=subprocess.DEVNULL)
    sys.path.insert(0, str(directory))


def enum_names(cls):
    return {value: name for name, value in vars(cls).items() if type(value) is int}


def union(table, cls):
    obj = cls()
    obj.Init(table.Bytes, table.Pos)
    return obj


def xnn_graph(buf, start, size, named, nodes, dtypes, linear, named_used):
    from fb_xnnpack.XNNGraph import XNNGraph
    from fb_xnnpack.XNodeUnion import XNodeUnion
    from fb_xnnpack.XValueUnion import XValueUnion
    from fb_xnnpack.XNNDatatype import XNNDatatype
    from fb_xnnpack.XNNTensorValue import XNNTensorValue
    from fb_xnnpack.XNNQuantizedTensorValue import XNNQuantizedTensorValue
    from fb_xnnpack.PerChannelGroupQuant import PerChannelGroupQuant
    from fb_xnnpack.XNNFullyConnected import XNNFullyConnected
    from fb_xnnpack.XNNQuantParams import XNNQuantParams

    require(size >= 30 and buf[start + 4:start + 8] == b"XH00", "expected XNNPACK wrapper")
    length, graph_off, graph_size, const_off, const_size = struct.unpack_from("<HIIIQ", buf, start + 8)
    require(30 <= length <= graph_off and graph_size >= 8 and
            graph_off + graph_size <= const_off <= const_off + const_size <= size,
            "invalid XNNPACK subgraph ranges")
    # Limit access to the metadata bytes. Never copy or read weight/scale tensors.
    flat = buf[start + graph_off:start + graph_off + graph_size]
    require(flat[4:8] == b"XN01", "expected XN01 serialization")
    graph = XNNGraph.GetRootAs(flat)
    dtype_name = enum_names(XNNDatatype)
    node_name = enum_names(XNodeUnion)
    values = {}
    for i in range(graph.XvaluesLength()):
        value = graph.Xvalues(i)
        kind = value.XvalueUnionType()
        group = 0
        if kind == XValueUnion.XNNTensorValue:
            tensor = union(value.XvalueUnion(), XNNTensorValue)
        else:
            require(kind == XValueUnion.XNNQuantizedTensorValue, "unknown XNNPACK value type")
            qt = union(value.XvalueUnion(), XNNQuantizedTensorValue)
            tensor = qt.TensorValue()
            if qt.QuantParamsType() == XNNQuantParams.PerTokenDynamicQuant:
                from fb_xnnpack.PerTokenDynamicQuant import PerTokenDynamicQuant
                params = union(qt.QuantParams(), PerTokenDynamicQuant)
                require(tensor.Datatype() == XNNDatatype.xnn_datatype_qdint8 and
                        params.NumNonbatchDims() == 1, "unexpected dynamic quantization metadata")
            else:
                require(qt.QuantParamsType() == XNNQuantParams.PerChannelGroupQuant and
                        tensor.Datatype() == XNNDatatype.xnn_datatype_qbint4 and tensor.DimsLength() == 2,
                        "unexpected blockwise tensor metadata")
                params = union(qt.QuantParams(), PerChannelGroupQuant)
                group, count = params.GroupSize(), params.NumScales()
                rows, cols = tensor.Dims(0), tensor.Dims(1)
                require(group == 128 and params.ChannelDim() == 0 and
                        rows > 0 and cols > 0 and cols % group == 0 and count == rows * cols // group,
                        "unexpected blockwise scale dimensions")
                for idx, nbytes in ((params.ScaleBufferIdx(), 2 * count),
                                    (tensor.ConstantBufferIdx(), rows * cols // 2)):
                    require(0 < idx < graph.ConstantDataLength(), "invalid named constant index")
                    entry = graph.ConstantData(idx)
                    require(entry.Offset() == (1 << 64) - 1 and
                            entry.Size() == nbytes and named.get(entry.NamedKey()) == nbytes,
                            "missing or inconsistent named constant range")
                    named_used.add(entry.NamedKey())
        dtype = dtype_name[tensor.Datatype()]
        dtypes[dtype] += 1
        require(tensor.IdOut() not in values, "duplicate XNNPACK value id")
        values[tensor.IdOut()] = (dtype, group)
    for i in range(graph.XnodesLength()):
        node = graph.Xnodes(i)
        kind = node_name[node.XnodeUnionType()]
        require(kind in NODE_APIS, "unmapped XNNPACK node")
        nodes[kind] += 1
        if kind == "XNNFullyConnected":
            fc = union(node.XnodeUnion(), XNNFullyConnected)
            act, _ = values[fc.Input1Id()]
            weight, group = values[fc.FilterId()]
            output, _ = values[fc.OutputId()]
            linear[(act, weight, group, output)] += 1


def inspect_program(buf):
    from executorch_flatbuffer.Program import Program
    from executorch_flatbuffer.InstructionArguments import InstructionArguments as IA
    from executorch_flatbuffer.KernelCall import KernelCall
    from executorch_flatbuffer.DelegateCall import DelegateCall
    from executorch_flatbuffer.DataLocation import DataLocation
    from executorch_flatbuffer.KernelTypes import KernelTypes
    from executorch_flatbuffer.ScalarType import ScalarType
    from executorch_flatbuffer.Tensor import Tensor
    from executorch_flatbuffer.TensorList import TensorList
    from executorch_flatbuffer.OptionalTensorList import OptionalTensorList

    require(buf[4:8] == b"ET12", "expected ET12 program")
    magic, length, program_bytes, base, segment_bytes = struct.unpack_from("<4sIQQQ", buf, 8)
    require(magic == b"eh00" and length == 32 and 40 <= program_bytes <= base and
            base + segment_bytes == len(buf), "unexpected PTE segment layout")
    program = Program.GetRootAs(buf[:program_bytes])

    def segment(index):
        require(0 <= index < program.SegmentsLength(), "invalid PTE segment index")
        seg = program.Segments(index)
        require(seg.Offset() + seg.Size() <= segment_bytes, "invalid PTE segment range")
        return base + seg.Offset(), seg.Size()

    named = {}
    for i in range(program.NamedDataLength()):
        data = program.NamedData(i)
        require(data.Key() and data.Key() not in named, "duplicate or missing named data")
        named[data.Key()] = segment(data.SegmentIndex())[1]

    scalar = enum_names(ScalarType)
    types = enum_names(KernelTypes)
    calls, nodes, dtypes, linear = Counter(), Counter(), Counter(), Counter()
    signatures = defaultdict(Counter)
    methods, named_used = {}, set()
    for i in range(program.ExecutionPlanLength()):
        plan = program.ExecutionPlan(i)
        method = plan.Name().decode("ascii")
        used_delegates, use = set(), Counter()

        def value_sig(index, tensor_only=False):
            require(0 <= index < plan.ValuesLength(), "invalid EValue index")
            val = plan.Values(index)
            kind = val.ValType()
            if kind == KernelTypes.Tensor:
                t = union(val.Val(), Tensor)
                order = ",".join(str(t.DimOrder(k)) for k in range(t.DimOrderLength()))
                return f"{scalar[t.ScalarType()]}[{order}]"
            require(not tensor_only, "non-tensor entry in a tensor list")
            if kind in (KernelTypes.TensorList, KernelTypes.OptionalTensorList):
                cls = TensorList if kind == KernelTypes.TensorList else OptionalTensorList
                items = union(val.Val(), cls)
                entries = [value_sig(items.Items(k), True) if items.Items(k) >= 0 else "Null"
                           for k in range(items.ItemsLength())]
                return types[kind] + "(" + ",".join(entries) + ")"
            return types[kind]

        for j in range(plan.ChainsLength()):
            chain = plan.Chains(j)
            for k in range(chain.InstructionsLength()):
                instr = chain.Instructions(k)
                kind = instr.InstrArgsType()
                if kind == IA.KernelCall:
                    call = union(instr.InstrArgs(), KernelCall)
                    require(0 <= call.OpIndex() < plan.OperatorsLength(), "invalid operator index")
                    op = plan.Operators(call.OpIndex())
                    name, suffix = op.Name().decode("ascii"), (op.Overload() or b"").decode("ascii")
                    key = f"{name}.{suffix}" if suffix else name
                    sig = " ".join(value_sig(call.Args(a)) for a in range(call.ArgsLength()))
                    calls[key] += 1
                    signatures[key][sig] += 1
                    use["kernel_calls"] += 1
                elif kind == IA.DelegateCall:
                    call = union(instr.InstrArgs(), DelegateCall)
                    used_delegates.add(call.DelegateIndex())
                    use["delegate_calls"] += 1
                else:
                    require(kind in (IA.MoveCall, IA.JumpFalseCall, IA.FreeCall), "unknown instruction")
                    use["non_operator_instructions"] += 1
        require(used_delegates == set(range(plan.DelegatesLength())), "unexpected delegate table")
        for idx in sorted(used_delegates):
            d = plan.Delegates(idx)
            ref = d.Processed()
            require(d.Id() == b"XnnpackBackend" and ref.Location() == DataLocation.SEGMENT,
                    "unexpected delegate or payload storage")
            xnn_graph(buf, *segment(ref.Index()), named, nodes, dtypes, linear, named_used)
        methods[method] = {"chains": plan.ChainsLength(), **dict(use)}
    return {
        "program_identifier": "ET12", "delegate_identifier": "XH00/XN01",
        "program_metadata_bytes": program_bytes, "segments": program.SegmentsLength(),
        "named_pte_entries": len(named), "named_weight_or_scale_entries_checked": len(named_used),
        "methods": methods,
        "operators": {k: {"calls": n, "argument_metadata": dict(sorted(signatures[k].items()))}
                      for k, n in sorted(calls.items())},
        "delegate_nodes": dict(sorted(nodes.items())), "delegate_value_types": dict(sorted(dtypes.items())),
        "linear_signatures": [dict(activation=a, weight=w, group=g, output=o, calls=n)
                              for (a, w, g, o), n in sorted(linear.items())],
    }


def static_status(coverage):
    return "static_names_present" if coverage and all(
        group and all(group.values()) for group in coverage.values()) else "static_gap"


def compare_native(native, nm, graph):
    # A name in immutable ELF bytes and a defined entry point are necessary,
    # not proof of registry initialization, dtype support or execution.
    with native.open("rb") as f, mmap.mmap(f.fileno(), 0, access=mmap.ACCESS_READ) as elf:
        require(elf[:6] == b"\x7fELF\x02\x01" and
                struct.unpack_from("<HH", elf, 16) == (3, 183), "expected AArch64 ET_DYN")
        names = {key: elf.find(b"\0" + key.encode() + b"\0") >= 0 for key in graph["operators"]}
    symbols = subprocess.run([str(nm.resolve()), "--defined-only", "--format=posix", str(native)],
                             check=True, timeout=30, capture_output=True, text=True).stdout
    defined = {line.split()[0] for line in symbols.splitlines() if line}
    apis = {NODE_APIS[node]: NODE_APIS[node] in defined for node in graph["delegate_nodes"]}
    return {"expected_operator_names_in_elf": names, "xnnpack_node_apis_defined": dict(sorted(apis.items()))}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("model", "tokenizer", "executorch_source", "flatc", "native", "llvm_nm"):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    model = json.loads((ROOT / "config/local-inference-model.json").read_text())
    native_ref = json.loads((ROOT / "work/WORK-0015-android-local-inference/"
                             "android-optimized-jni-link-20261208.json").read_text())["artifact"]
    try:
        require(sys.flags.isolated and version("flatbuffers") == "25.12.19",
                "pinned isolated FlatBuffers runtime required")
        model_id = digest(args.model, model["model_sha256"], model["model_bytes"])
        tokenizer_id = digest(args.tokenizer, model["tokenizer_sha256"], model["tokenizer_bytes"])
        native_id = digest(args.native, native_ref["sha256"], native_ref["bytes"])
        digest(args.flatc, FLATC)
        digest(args.executorch_source / "backends/xnnpack/runtime/XNNCompiler.cpp", XNN_COMPILER)
        with tempfile.TemporaryDirectory(prefix="p2p-schema-") as workdir:
            schema_classes(args.executorch_source, args.flatc, Path(workdir))
            with args.model.open("rb") as f, mmap.mmap(f.fileno(), 0, access=mmap.ACCESS_READ) as buf:
                graph = inspect_program(buf)
        coverage = compare_native(args.native, args.llvm_nm, graph)
        status = static_status(coverage)
        print(json.dumps({"schema_version": 1, "status": status,
                          "model": model_id, "tokenizer": tokenizer_id, "native": native_id,
                          **graph, "native_comparison": coverage, "model_executed": False}, indent=2))
        return 0 if status == "static_names_present" else 1
    except (OSError, ValueError, IndexError, KeyError, PackageNotFoundError,
            struct.error, subprocess.SubprocessError) as error:
        print(f"Static inventory rejected input: {type(error).__name__}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
