"""Linux process check for known-vs-unexpected libp2p Noise peer identity."""
import argparse
import select
import subprocess


def run(binary, *args):
    return subprocess.run([binary, *args], capture_output=True, text=True, timeout=10)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("binary")
    binary = parser.parse_args().binary
    with subprocess.Popen(
        [binary, "listen", "/ip4/127.0.0.1/tcp/0"],
        stdout=subprocess.PIPE,
        text=True,
    ) as listener:
        try:
            if not select.select([listener.stdout], [], [], 5)[0]:
                raise RuntimeError("listener did not become ready")
            marker, address, peer = listener.stdout.readline().strip().split()
            if marker != "LISTEN":
                raise RuntimeError("unexpected listener receipt")
            accepted = run(binary, "probe", address, peer)
            if accepted.returncode or accepted.stdout.strip() != f"AUTHENTICATED_PING {peer}":
                raise RuntimeError(f"pinned peer not authenticated: {accepted.stderr.strip()}")
            identity = run(binary, "fresh-peer-id")
            identity.check_returncode()
            rejected = run(binary, "probe", address, identity.stdout.strip())
            if rejected.returncode == 0 or "AUTHENTICATED_PING" in rejected.stdout:
                raise RuntimeError("wrong identity incorrectly accepted")
            if "WrongPeerId" not in rejected.stderr:
                raise RuntimeError(f"dial did not fail on identity binding: {rejected.stderr.strip()}")
            # A second valid ping excludes listener shutdown as the mismatch cause.
            again = run(binary, "probe", address, peer)
            if again.returncode or again.stdout.strip() != f"AUTHENTICATED_PING {peer}":
                raise RuntimeError("listener stopped answering after mismatch")
            print("PASS pinned Noise peer; PASS wrong PeerId rejected; PASS valid retry")
        finally:
            listener.terminate()


if __name__ == "__main__":
    main()
