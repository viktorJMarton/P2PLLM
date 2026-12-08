#!/usr/bin/env python3
"""Stage fresh, offline TLS identities for the two synthetic MASCOT lab roles."""

import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import stat
import subprocess
import sys

ROLES = ("P0", "P1")
OPENSSL = "/usr/bin/openssl"
ENV = {"PATH": "/usr/bin:/bin", "LC_ALL": "C", "HOME": "/nonexistent",
       "OPENSSL_CONF": "/dev/null"}


def openssl(*args: str, step: str) -> bytes:
    try:
        return subprocess.run(
            [OPENSSL, *args], env=ENV, check=True, capture_output=True,
            timeout=15, stdin=subprocess.DEVNULL,
        ).stdout
    except (OSError, subprocess.SubprocessError):
        raise ValueError(f"OpenSSL failed during {step}") from None


def verify_role(directory: Path, role: str) -> dict[str, str]:
    certificates = {}
    regular = set()
    links = set()
    for path in directory.iterdir():
        if path.is_symlink():
            target = os.readlink(path)
            if (not re.fullmatch(r"[a-f0-9]{8}\.[01]", path.name)
                    or target not in {f"{r}.pem" for r in ROLES} or target in links):
                raise ValueError("unexpected certificate trust link")
            links.add(target)
        elif path.is_file():
            regular.add(path.name)
        else:
            raise ValueError("unexpected entry in role trust directory")
    if regular != {"P0.pem", "P1.pem", f"{role}.key"} or links != {"P0.pem", "P1.pem"}:
        raise ValueError("incorrect role trust inventory")
    key = directory / f"{role}.key"
    if stat.S_IMODE(key.stat().st_mode) != 0o600 or key.stat().st_nlink != 1:
        raise ValueError("private key permissions or link count differ")
    key_public = openssl("pkey", "-in", str(key), "-pubout", step="public key derivation")
    own_cert = directory / f"{role}.pem"
    if openssl("x509", "-in", str(own_cert), "-pubkey", "-noout",
               step="certificate public key") != key_public:
        raise ValueError("local certificate and key disagree")
    for identity in ROLES:
        cert = directory / f"{identity}.pem"
        der = openssl("x509", "-in", str(cert), "-outform", "DER", step="fingerprint")
        certificates[identity] = hashlib.sha256(der).hexdigest()
        for purpose in ("sslserver", "sslclient"):
            openssl("verify", "-no-CAfile", "-no-CAstore", "-CApath", str(directory),
                    "-purpose", purpose, "-verify_hostname", identity, str(cert),
                    step="local trust and name verification")
    return certificates


def stage(destination: Path) -> dict:
    repo = Path(__file__).resolve().parents[1]
    if (not destination.is_absolute() or destination != destination.resolve()
            or destination == repo or repo in destination.parents):
        raise ValueError("use a new absolute unredirected path outside the repository")
    old_mode = os.umask(0o077)
    try:
        destination.mkdir(mode=0o700)
        try:
            for role in ROLES:
                parent = destination / role
                parent.mkdir(mode=0o700)
                directory = parent / "Player-Data"
                directory.mkdir(mode=0o700)
                openssl("req", "-new", "-x509", "-newkey", "rsa:2048", "-noenc",
                        "-sha256", "-days", "1", "-subj", f"/CN={role}",
                        "-addext", f"subjectAltName=DNS:{role}",
                        "-addext", "basicConstraints=critical,CA:FALSE",
                        "-addext", "keyUsage=critical,digitalSignature,keyEncipherment",
                        "-addext", "extendedKeyUsage=serverAuth,clientAuth",
                        "-keyout", str(directory / f"{role}.key"),
                        "-out", str(directory / f"{role}.pem"), step="ephemeral identity")
            for role, peer in (ROLES, ROLES[::-1]):
                directory = destination / role / "Player-Data"
                name = f"{peer}.pem"
                shutil.copyfile(destination / peer / "Player-Data" / name, directory / name)
                openssl("rehash", str(directory), step="explicit trust directory index")
            first, second = (verify_role(destination / r / "Player-Data", r) for r in ROLES)
            if first != second or len(set(first.values())) != 2:
                raise ValueError("unexpected certificate identity reuse or divergence")
        except BaseException:
            shutil.rmtree(destination)
            raise
    finally:
        os.umask(old_mode)
    return {"certificate_sha256": first, "roles": list(ROLES),
            "offline_trust_verified": True, "tls_handshake_executed": False,
            "parties_started": False}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("destination", type=Path)
    try:
        result = stage(parser.parse_args().destination)
    except (OSError, ValueError):
        print("TLS lab staging refused or failed; no approved role state", file=sys.stderr)
        return 2
    print(json.dumps(result, sort_keys=True))
    return 0


if __name__ == "__main__":
    sys.exit(main())
