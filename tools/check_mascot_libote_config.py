#!/usr/bin/env python3
"""Check exact effective libOTe headers and staged Sodium resolution, not OT runtime."""

import argparse
import json
from pathlib import Path
import re
import sys

if __package__:
    from .check_mascot_ot_trace import gate
else:
    from check_mascot_ot_trace import gate

LIBOTE = {
    "ENABLE_SOFTSPOKEN_OT": "ON", "ENABLE_SILENTOT": "ON", "ENABLE_PPRF": "true",
    "ENABLE_MOCK_OT": None, "ENABLE_MRR_TWIST": None, "ENABLE_BITPOLYMUL": None,
    "ENABLE_SILENT_VOLE": None,
}
CRYPTO = {"ENABLE_SODIUM": "ON", "SODIUM_MONTGOMERY": None}
LIMIT = 32768


def check_header(path, expected):
    with path.open("rb") as stream:
        raw = stream.read(LIMIT + 1)
    if len(raw) > LIMIT:
        raise ValueError("configuration header too large")
    text = raw.decode("utf-8")
    for option, value in expected.items():
        name = re.escape(option)
        active = re.findall(rf"(?m)^[ \t]*#[ \t]*define[ \t]+{name}(?:[ \t]+([^\r\n]*))?$", text)
        inactive = re.findall(rf"(?m)^/\* #undef {name} \*/$", text)
        if value is None:
            ok = not active and len(inactive) == 1
        else:
            ok = active == [value] and not inactive
        if not ok:
            raise ValueError(f"unexpected effective setting: {option}")


def check_sodium_trace(path, helper, include, archive):
    expected = {
        ("add_library", ("sodium", "STATIC", "IMPORTED")),
        ("set_property", ("TARGET", "sodium", "PROPERTY", "IMPORTED_LOCATION", str(archive))),
        ("target_include_directories",
         ("sodium", "INTERFACE", f"$<BUILD_INTERFACE:{include}>", "$<INSTALL_INTERFACE:>")),
    }
    observed = set()
    with path.open("rb") as stream:
        stream.readline()
        for line in stream:
            row = json.loads(line)
            command, args = row["cmd"].lower(), row["args"]
            is_target = (
                (command in {"add_library", "target_include_directories"} and args[:1] == ["sodium"])
                or (command == "set_property" and args[:2] == ["TARGET", "sodium"])
            )
            if is_target:
                key = (command, tuple(args))
                if key not in expected or key in observed or Path(row["file"]) != helper:
                    raise ValueError("unexpected Sodium target trace")
                observed.add(key)
    if observed != expected:
        raise ValueError("staged Sodium target not observed")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("scratch", type=Path)
    parser.add_argument("source", type=Path)
    parser.add_argument("cmake_modules", type=Path)
    args = parser.parse_args()
    try:
        root = args.scratch.resolve(strict=True)
        build = root / "libote-build"
        trace = root / "libote-build.trace"
        receipt = gate(trace, root / "lower", "crypto-config",
                       args.cmake_modules.resolve(strict=True), root / "ld/include")
        helper = args.source.resolve(strict=True) / "cryptoTools/cmake/cryptoToolsDepHelper.cmake"
        stage = root / "sodium/stage/usr"
        check_sodium_trace(trace, helper, stage / "include", stage / "lib/x86_64-linux-gnu/libsodium.a")
        check_header(build / "libOTe/config.h", LIBOTE)
        check_header(build / "cryptoTools/cryptoTools/Common/config.h", CRYPTO)
    except (OSError, ValueError, KeyError, TypeError, RecursionError):
        print("libOTe configuration rejected", file=sys.stderr)
        return 2
    receipt.update(phase="libote-config", exact_static_sodium_observed=True,
                   effective_headers_verified=True, libote_runtime_executed=False)
    print(json.dumps(receipt, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
