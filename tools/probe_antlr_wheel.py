"""Rebuild one pinned Qwen dependency in isolation and report exact hash parity."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import platform
import subprocess
import sys
import tempfile
from urllib.request import urlopen
import venv

ROOT = Path(__file__).resolve().parents[1]
PINS = (
    ("antlr4-python3-runtime-4.9.3.tar.gz",
     "3e/38/7859ff46355f76f8d19459005ca000b6e7012f2f1ca597746cbcd1fbfe5e",
     "f224469b4168294902bb1efa80a8bf7855f24c99aef99cbefc1bcd3cce77881b"),
    ("setuptools-77.0.3-py3-none-any.whl",
     "a9/07/99f2cefae815c66eb23148f15d79ec055429c38fa8986edcc712ab5f3223",
     "67122e78221da5cf550ddd04cf8742c8fe12094483749a792d56cd669d6cf58c"),
    ("wheel-0.45.1-py3-none-any.whl",
     "0b/2c/87f3254fd8ffd29e4c02732eee68a83a1d3c346ae39bc6822dcbcb697f2b",
     "708e7481cc80179af0e556bbf0cc00b8444c7321e2700b8d8580231d13017248"),
)
EXPECTED_WHEEL = "antlr4_python3_runtime-4.9.3-py3-none-any.whl"
MAX_INPUT_BYTES = 4 << 20


def stage_pin(out, pin, inputs=None):
    filename, location, digest = pin
    with ((inputs / filename).open("rb") if inputs is not None else
          urlopen(f"https://files.pythonhosted.org/packages/{location}/{filename}", timeout=30)) as response:
        raw = response.read(MAX_INPUT_BYTES + 1)
    if len(raw) > MAX_INPUT_BYTES or hashlib.sha256(raw).hexdigest() != digest:
        raise ValueError("pinned_build_input_mismatch")
    target = out / filename
    target.write_bytes(raw)
    return target


def check_pins(resolution):
    build = resolution["antlr_build"]
    manifest_expected = next(p["sha256"] for p in resolution["packages"]
                             if p["name"] == "antlr4-python3-runtime" and p["version"] == "4.9.3")
    if (build["sdist_sha256"] != PINS[0][2] or build["wheel_sha256"] != manifest_expected or
            build["source_date_epoch"] != 1636156800 or build["setuptools"] != "77.0.3" or
            build["wheel"] != "0.45.1" or build["setup_py_reviewed"] is not True):
        raise ValueError("build_recipe_manifest_mismatch")
    return build


def probe(inputs=None):
    resolution = json.loads((ROOT / "config/model-baselines.json").read_text(
        encoding="utf-8"))["runtime"]["dependency_resolution"]
    config = check_pins(resolution)
    with tempfile.TemporaryDirectory(prefix="qwen-wheel-probe-") as directory:
        root = Path(directory)
        source, setuptools, wheel = [stage_pin(root, pin, inputs) for pin in PINS]
        runtime = root / "build-venv"
        venv.EnvBuilder(with_pip=True).create(runtime)
        python = runtime / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
        env = {k: v for k, v in os.environ.items()
               if k not in ("PYTHONHOME", "PYTHONPATH") and not k.startswith("PIP_")}
        env.update(SOURCE_DATE_EPOCH=str(config["source_date_epoch"]), PIP_CONFIG_FILE=os.devnull)
        pip = [str(python), "-I", "-m", "pip", "--disable-pip-version-check", "--no-cache-dir"]
        subprocess.run([*pip, "install", "--no-index", "--no-deps", setuptools, wheel],
                       cwd=root, env=env, check=True, timeout=180)
        subprocess.run([*pip, "wheel", "--no-index", "--no-deps", "--no-build-isolation",
                        "--wheel-dir", "dist", source], cwd=root, env=env, check=True, timeout=180)
        target = root / "dist" / EXPECTED_WHEEL
        if sorted(p.name for p in target.parent.iterdir()) != [EXPECTED_WHEEL]:
            raise ValueError("unexpected_wheel_output")
        with target.open("rb") as stream:
            observed = hashlib.file_digest(stream, "sha256").hexdigest()
        expected = config["wheel_sha256"]
        return {"status": "matched" if observed == expected else "mismatch",
                "python": platform.python_version(), "system": platform.system(),
                "architecture": platform.machine(), "observed_sha256": observed,
                "expected_sha256": expected, "model_run": False}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--inputs", type=Path, help="Use already downloaded input files instead of the network.")
    args = parser.parse_args()
    try:
        result = probe(args.inputs)
    except (OSError, ValueError, KeyError, StopIteration, subprocess.SubprocessError) as error:
        print(json.dumps({"status": "failed", "error_type": type(error).__name__, "model_run": False}))
        return 2
    print(json.dumps(result), flush=True)
    return 0 if result["status"] == "matched" else 1


if __name__ == "__main__":
    raise SystemExit(main())
