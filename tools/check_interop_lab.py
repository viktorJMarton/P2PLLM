"""Run the independent public-fixture TCP loopback lab on pinned host binaries."""
import os
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools.run_checks import CheckError, safe_path

BUILD_DIR = "target/interop-lab"
BINS = {"P2P_LAB_PEER_BIN": "p2p-lab-peer", "P2P_LAB_CLIENT_BIN": "p2p-lab-client"}


def test_environment(root, parent_env):
    env = dict(parent_env)
    suffix = ".exe" if os.name == "nt" else ""
    for variable, name in BINS.items():
        binary = safe_path(root, f"{BUILD_DIR}/debug/{name}{suffix}")
        if not binary.is_file():
            raise CheckError("interop_lab_build_missing")
        env[variable] = str(binary)
    return env


def run(root=ROOT):
    env = test_environment(root, os.environ)
    return subprocess.run(
        [sys.executable, "-m", "unittest", "discover", "-s", "tests/interop", "-p", "test_*.py", "-v"],
        cwd=root, env=env, check=False,
    ).returncode


if __name__ == "__main__":
    try:
        raise SystemExit(run())
    except (OSError, CheckError) as error:
        print(f"interop_lab_prerequisite_failure: {type(error).__name__}", file=sys.stderr)
        raise SystemExit(2)
