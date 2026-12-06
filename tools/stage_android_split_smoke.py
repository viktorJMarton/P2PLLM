"""Generate only the known synthetic PTE/PTDs and a native exact-byte guard."""
import argparse
import json
from pathlib import Path
import tempfile
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools import executorch_split_host_probe as host
PIN = ROOT / "work/WORK-0006-private-shared-learning/linux-split-host-control-20261206.json"


def stage(directory):
    host.check_runtime()
    lock = json.loads(PIN.read_bytes())
    if lock["status"] != "observed" or lock["source_revision"] != host.REVISION:
        raise host.ProbeError("unverified_canonical_fixture")
    directory.mkdir(mode=0o700)
    with tempfile.TemporaryDirectory(prefix="p2p-smoke-generate-") as tmp:
        root = Path(tmp)
        for name, values in host.ADAPTERS.items():
            host.emit(root / name, values)
        data = {
            "pte": host.checked_bytes(root / "a/toy.pte", lock["pte"]),
            **{name: host.checked_bytes(root / name / host.SIDE_NAME, lock["ptd"][name])
               for name in host.ADAPTERS},
        }
        if host.checked_bytes(root / "b/toy.pte", lock["pte"]) != data["pte"]:
            raise host.ProbeError("noncanonical_second_graph")
    (directory / "toy.pte").write_bytes(data["pte"])
    for arm in ("a", "b"):
        (directory / f"adapter-{arm}.ptd").write_bytes(data[arm])
    damaged = bytearray(data["a"])
    damaged[-1] ^= 1
    (directory / "corrupt.ptd").write_bytes(damaged)
    records = ["#pragma once", "#include <array>"]
    for name, raw in data.items():
        records.append(f"inline constexpr std::array<unsigned char, {len(raw)}> fixture_{name} = {{")
        for i in range(0, len(raw), 16):
            records.append("  " + ",".join(f"0x{x:02x}" for x in raw[i:i + 16]) + ",")
        records.append("};")
    (directory / "fixture_bytes.h").write_text("\n".join(records) + "\n", encoding="ascii")
    result = {"synthetic_only": True, "source_revision": host.REVISION, "pte": lock["pte"], "ptd": lock["ptd"]}
    (directory / "fixture-receipt.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    args = parser.parse_args()
    stage(args.directory)


if __name__ == "__main__":
    main()
