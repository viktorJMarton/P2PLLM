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
}
TOOL_PATHS = {"/usr/bin/cc", "/usr/bin/c++", "/usr/bin/ld", "/usr/bin/uname"}
BLOCKED = {"add_custom_command", "add_custom_target", "execute_program", "try_run"}
LIMIT = 16 * 1024**2
LINE_LIMIT = 256 * 1024


def gate(path, build, phase):
    permitted = PHASE_PACKAGES[phase]
    seen, files = set(), set()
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
            if command == "execute_process":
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
                 build / "macoro/macoro/macoroConfig.cmake"} if phase == "coproto-config" else set())
    if not commands or seen != permitted or files != required:
        raise ValueError("expected staged package provenance was not observed")
    return {"phase": phase, "lines": commands, "packages": sorted(seen),
            "configure_trace_only": True, "privacy_verified": False}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("trace", type=Path)
    parser.add_argument("build_root", type=Path)
    parser.add_argument("phase", choices=PHASE_PACKAGES)
    args = parser.parse_args()
    try:
        result = gate(args.trace, args.build_root.resolve(strict=True), args.phase)
    except (OSError, ValueError, KeyError, TypeError, IndexError, AttributeError, RecursionError):
        print("lower OT CMake trace rejected", file=sys.stderr)
        return 2
    print(json.dumps(result, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
