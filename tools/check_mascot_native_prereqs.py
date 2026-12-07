#!/usr/bin/env python3
"""Check host C++ headers and link inputs for the pinned MASCOT candidate."""

import argparse
import hashlib
import json
import os
from pathlib import Path
import platform
import shutil
import subprocess
import tempfile

PROBES = {
    "gmp": (
        "#include <gmpxx.h>\n#include <sstream>\n"
        "int main(){ mpz_class in(7); std::ostringstream stream; stream << in; return int(in.get_si()); }\n",
        ("gmpxx", "gmp"),
    ),
    "openssl": (
        "#include <openssl/ssl.h>\n"
        "int main(){ SSL_CTX *ctx = SSL_CTX_new(TLS_method()); SSL_CTX_free(ctx); "
        "return EVP_sha256() == nullptr; }\n",
        ("ssl", "crypto"),
    ),
    "sodium": ("#include <sodium.h>\nint main(){ return sodium_init(); }\n", ("sodium",)),
    "boost_filesystem": (
        "#include <boost/filesystem.hpp>\n"
        "int main(){ return int(boost::filesystem::file_size(boost::filesystem::path(\".\"))); }\n",
        ("boost_filesystem",),
    ),
    "boost_iostreams": (
        "#include <boost/iostreams/filter/gzip.hpp>\n"
        "int main(){ boost::iostreams::gzip_compressor gzip; return 0; }\n",
        ("boost_iostreams",),
    ),
}


def which(command):
    found = shutil.which(command)
    return Path(found).resolve(strict=True) if found else None


def invoke(argv):
    return subprocess.run(
        argv, capture_output=True, timeout=30, check=False,
        env={key: os.environ[key] for key in ("PATH", "HOME") if key in os.environ}
            | {"LC_ALL": "C"},
    )


def tool_identity(path):
    if path is None:
        return None
    outcome = invoke([str(path), "--version"])
    lines = (outcome.stdout or outcome.stderr).decode("utf-8", "replace").splitlines()
    with path.open("rb") as stream:
        return {"sha256": hashlib.file_digest(stream, "sha256").hexdigest(),
                "version": lines[0][:160] if lines and outcome.returncode == 0 else None}


def phase(argv):
    try:
        return "ok" if invoke(argv).returncode == 0 else "failed"
    except (OSError, subprocess.TimeoutExpired):
        return "unavailable"


def probe(compiler, directory, source, libraries):
    # Link checks never execute their generated test programs.
    src, obj, exe = (directory / name for name in ("probe.cpp", "probe.o", "probe.bin"))
    src.write_text(source, encoding="ascii")
    compile_status = phase([str(compiler), "-std=c++20", "-c", str(src), "-o", str(obj)])
    link_status = "not_attempted"
    if compile_status == "ok":
        link_status = phase([str(compiler), str(obj), *[f"-l{lib}" for lib in libraries], "-o", str(exe)])
    return {"compile": compile_status, "link": link_status}


def inspect(compiler, cmake):
    binaries = {"cxx": compiler, "make": which("make"), "cmake": cmake,
                "readelf": which("readelf")}
    if compiler is not None:
        for component in ("as", "ld", "cc1plus"):
            result = invoke([str(compiler), f"-print-prog-name={component}"])
            name = result.stdout.decode("utf-8", "replace").strip()
            binaries[component] = which(name) if result.returncode == 0 and name else None
    identity = {k: tool_identity(v) for k, v in binaries.items()}
    checks = {}
    with tempfile.TemporaryDirectory(prefix="mascot-native-probes-") as tmp:
        for key, (source, libraries) in PROBES.items():
            directory = Path(tmp) / key
            directory.mkdir()
            checks[key] = (probe(compiler, directory, source, libraries) if compiler
                           else {"compile": "unavailable", "link": "not_attempted"})
    complete = (all(identity.values()) and compiler is not None
                and all(v["link"] == "ok" for v in checks.values()))
    return {
        "schema_version": 1, "status": "host_probes_passed_only" if complete else "host_prereqs_incomplete",
        "platform": {"os": platform.system(), "machine": platform.machine()},
        "tools": identity, "checks": checks,
        "upstream_build_executed": False, "probe_executables_run": False,
        "ot_dependency_closure_verified": False, "runtime_executed": False,
        "privacy_verified": False,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--compiler", default="g++", help="explicit local GCC C++ driver")
    parser.add_argument("--cmake", default="cmake", help="explicit local CMake")
    args = parser.parse_args()
    try:
        result = inspect(which(args.compiler), which(args.cmake))
    except (OSError, ValueError, subprocess.SubprocessError):
        parser.exit(2, "could not collect local toolchain identity\n")
    print(json.dumps(result, indent=2))
    return 0 if result["status"] == "host_probes_passed_only" else 1


if __name__ == "__main__":
    raise SystemExit(main())
