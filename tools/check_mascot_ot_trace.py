#!/usr/bin/env python3
"""Gate the CMake-language trace of the pinned lower OT build, not a syscall trace."""
import argparse
import json
from pathlib import Path
import sys

PHASE_PACKAGES = {
    "function-config": set(), "function-stage": set(),
    "macoro-config": {"Threads"},
    "coproto-config": {"Threads", "macoro", "function2"},
    "crypto-config": {"Threads", "macoro", "function2", "coproto"},
}
TOOL_PATHS = {"/usr/bin/cc", "/usr/bin/c++", "/usr/bin/ld", "/usr/bin/uname"}
BLOCKED = {"add_custom_command", "add_custom_target", "execute_program"}
ISA_TESTS = {
    "RUN_SSE2_1adb98f42347341c7a42588bcfb42d62_EXITCODE",
    "RUN_AVX_cf78d4f46bb79f562fe98d0dbcb4d371_EXITCODE",
    "RUN_AVX2_0de248a42b833274bc220715339542b4_EXITCODE",
    "RUN_AVX512_9e02ca31b8a99567c9af5dec937654e3_EXITCODE",
    "RUN_BMI2_876cebe9dcd9fb266537d516614905e2_EXITCODE",
}
LIMIT = 16 * 1024**2
LINE_LIMIT = 256 * 1024


def gate(path, build, phase, cmake_modules=None, libdivide_include=None):
    permitted = PHASE_PACKAGES[phase]
    crypto = phase == "crypto-config"
    if crypto and (cmake_modules is None or libdivide_include is None):
        raise ValueError("missing exact cryptoTools trace inputs")
    seen, files, isa = set(), set(), set()
    used_libdivide = False
    commands = 0
    if not path.is_file() or not 0 < path.stat().st_size <= LIMIT:
        raise ValueError("invalid bounded trace file")
    with path.open("rb") as stream:
        if json.loads(stream.readline(LINE_LIMIT)) != {"version": {"major": 1, "minor": 2}}:
            raise ValueError("unexpected trace version")
        remaining = LIMIT
        while raw := stream.readline(LINE_LIMIT + 1):
            remaining -= len(raw)
            if remaining < 0 or len(raw) > LINE_LIMIT:
                raise ValueError("trace exceeds limits")
            row = json.loads(raw)
            command, args, source = row["cmd"].lower(), row["args"], Path(row["file"])
            commands += 1
            if command in BLOCKED or command.startswith(("fetchcontent_", "externalproject_")):
                raise ValueError("unapproved configure command")
            if source.parent.name == "thirdparty" and source.suffix == ".cmake":
                raise ValueError("upstream dependency retrieval helper executed")
            if command == "file" and args and args[0].upper() in {"DOWNLOAD", "UPLOAD"}:
                raise ValueError("unexpected CMake network operation")
            if command == "try_run":
                if (not crypto or source != cmake_modules / "Internal/CheckSourceRuns.cmake"
                        or not args or args[0] not in ISA_TESTS or args[0] in isa):
                    raise ValueError("unapproved configure execution")
                isa.add(args[0])
            if command == "target_include_directories" and args and args[0] == "libdivide":
                if not crypto or args != ["libdivide", "INTERFACE",
                                          f"$<BUILD_INTERFACE:{libdivide_include}>", "$<INSTALL_INTERFACE:>"]:
                    raise ValueError("unexpected libdivide include path")
                used_libdivide = True
            if command == "execute_process" and not (
                    crypto and source == cmake_modules / "FindPkgConfig.cmake"
                    and args[:4] == ["COMMAND", "/usr/bin/pkg-config", "", "--version"]
                    and args.count("COMMAND") == 1):
                invoked = [args[i+1] for i, value in enumerate(args[:-1]) if value == "COMMAND"]
                if not invoked or args[0] != "COMMAND" or not set(invoked) <= TOOL_PATHS:
                    raise ValueError("unapproved configure subprocess")
            if command == "find_package":
                if not args or args[0] not in permitted:
                    raise ValueError("unexpected package resolution")
                seen.add(args[0])
            if source.name in {"function2Config.cmake", "macoroConfig.cmake", "coprotoConfig.cmake"}:
                files.add(source)
    required = ({build / "stage/lib/cmake/function2/function2Config.cmake",
                 build / "macoro/macoro/macoroConfig.cmake"} if phase in {"coproto-config", "crypto-config"} else set())
    if crypto:
        required.add(build / "coproto/coproto/coprotoConfig.cmake")
        if not used_libdivide or isa != ISA_TESTS:
            raise ValueError("expected include path or ISA probes not observed")
    if not commands or seen != permitted or files != required:
        raise ValueError("expected staged package provenance was not observed")
    return {"phase": phase, "lines": commands, "packages": sorted(seen),
            "configure_trace_only": True, "privacy_verified": False}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("trace", type=Path)
    parser.add_argument("build_root", type=Path)
    parser.add_argument("phase", choices=PHASE_PACKAGES)
    parser.add_argument("--cmake-modules", type=Path)
    parser.add_argument("--libdivide-include", type=Path)
    args = parser.parse_args()
    try:
        result = gate(args.trace, args.build_root.resolve(strict=True), args.phase,
                      args.cmake_modules, args.libdivide_include)
    except (OSError, ValueError, KeyError, TypeError, IndexError, AttributeError, RecursionError):
        print("lower OT CMake trace rejected", file=sys.stderr)
        return 2
    print(json.dumps(result, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
