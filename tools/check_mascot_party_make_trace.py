#!/usr/bin/env python3
"""Check bounded GNU Make recipe lines for a scoped MP-SPDZ build, not syscalls."""

import argparse
import json
from pathlib import Path
import re
import shlex
import sys

LIMIT = 16 * 1024**2
LINE_LIMIT = 256 * 1024
TRACE = re.compile(r"^[A-Za-z0-9_./-]+:\d+: update target '([^']+)' due to: .*$")
OBJECT = re.compile(r"[A-Za-z0-9_.+^/-]+\.o")
KNOWN_OUTPUTS = {"libSPDZ.so", "mascot-party.x"}
SHELL_WORDS = set(";|&<>$\x60")


def classify(path):
    if not path.is_file() or not 0 < path.stat().st_size <= LIMIT:
        raise ValueError("unreadable or oversized Make trace")
    events, compiler_targets = 0, []
    pending = None
    with path.open("rb") as stream:
        while raw := stream.readline(LINE_LIMIT + 1):
            if len(raw) > LINE_LIMIT:
                raise ValueError("oversized Make trace line")
            line = raw.decode("utf-8").rstrip("\r\n")
            if match := TRACE.fullmatch(line):
                if pending is not None:
                    raise ValueError("recipe without observed command")
                target = match[1]
                if not OBJECT.fullmatch(target) and target not in KNOWN_OUTPUTS:
                    raise ValueError("unexpected Make target")
                if Path(target).is_absolute() or ".." in Path(target).parts:
                    raise ValueError("unexpected Make output path")
                pending = target
                events += 1
            elif pending is not None:
                if not line.startswith("/usr/bin/c++ "):
                    raise ValueError("unexpected Make recipe")
                if set(line) & SHELL_WORDS:
                    raise ValueError("unexpected shell syntax in recipe")
                words = shlex.split(line)
                if words.count("-o") != 1 or words[words.index("-o") + 1] != pending:
                    raise ValueError("compiler output disagrees with traced target")
                if OBJECT.fullmatch(pending):
                    if words.count("-c") != 1 or not any(w.endswith(".cpp") for w in words):
                        raise ValueError("unexpected translation unit recipe")
                elif "-c" in words:
                    raise ValueError("expected link recipe")
                compiler_targets.append(pending)
                pending = None
    if pending is not None or not events or len(set(compiler_targets)) != events:
        raise ValueError("incomplete or duplicate traced recipes")
    return {"recipes": events, "compile_recipes": sum(bool(OBJECT.fullmatch(w)) for w in compiler_targets),
            "link_recipes": sorted(set(compiler_targets) & KNOWN_OUTPUTS),
            "make_recipe_trace_only": True, "runtime_executed": False, "privacy_verified": False}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("trace", type=Path)
    try:
        result = classify(parser.parse_args().trace)
    except (OSError, ValueError, IndexError):
        print("MP-SPDZ Make trace rejected", file=sys.stderr)
        return 2
    print(json.dumps(result, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
