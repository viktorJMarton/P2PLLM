"""Drive one versioned synthetic job over the mutually pinned Noise lab."""
import argparse
import select
import subprocess
from contextlib import ExitStack, contextmanager


@contextmanager
def process(binary, *args):
    with subprocess.Popen([binary, *args], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                          stderr=subprocess.PIPE, text=True) as peer:
        try:
            yield peer
        finally:
            if peer.poll() is None:
                peer.kill()


def receive(peer, marker):
    if not select.select([peer.stdout], [], [], 5)[0]:
        raise RuntimeError(f"timed out waiting for {marker}")
    prefix, _, value = peer.stdout.readline().strip().partition(" ")
    if prefix != marker:
        raise RuntimeError(f"expected {marker}, got {prefix}")
    return value


def send(peer, value):
    peer.stdin.write(f"{value}\n")
    peer.stdin.flush()


def check_off_lan_denial(binary):
    address = "/ip4/192.0.2.1/tcp/4100"  # Documentation address, never dialed.
    denied = subprocess.run([binary, "square-listen", address], input="",
                            capture_output=True, text=True, timeout=5)
    marker = "expected explicit private IPv4/TCP lab address"
    if denied.returncode == 0 or denied.stdout or marker not in denied.stderr:
        raise RuntimeError("expected pre-bind address denial")
    with process(binary, "square-probe", "7") as client:
        pin = receive(client, "PEER")
        send(client, f"{pin} {address}")
        out, err = client.communicate(timeout=5)
        if client.returncode == 0 or out or marker not in err:
            raise RuntimeError("expected pre-dial address denial")
    print("PASS off-LAN listen and dial rejected before network setup")


def check(binary):
    with ExitStack() as stack:
        listener = stack.enter_context(process(binary, "square-listen", "/ip4/127.0.0.1/tcp/0"))
        known = stack.enter_context(process(binary, "square-probe", "7"))
        stranger = stack.enter_context(process(binary, "square-probe", "7"))
        server_id = receive(listener, "PEER")
        accepted_id = receive(known, "PEER")
        unlisted_id = receive(stranger, "PEER")
        if accepted_id == unlisted_id:
            raise RuntimeError("fixture reused a peer identity")
        send(listener, accepted_id)
        address = receive(listener, "READY")
        send(stranger, f"{server_id} {address}")
        out, err = stranger.communicate(timeout=10)
        if stranger.returncode == 0 or "SQUARE_OK" in out or not err:
            raise RuntimeError("non-allowlisted identity did not fail closed")
        send(known, f"{server_id} {address}")
        out, err = known.communicate(timeout=10)
        if known.returncode != 0 or out.strip() != "SQUARE_OK 49":
            raise RuntimeError(f"known peer could not complete its square: {out} {err}")
        receive(listener, "SERVED")
        if listener.wait(timeout=5) != 0:
            raise RuntimeError("listener failed after serving one request")
    print("PASS unlisted client rejected; PASS trusted client returned 49")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("binary")
    binary = parser.parse_args().binary
    check_off_lan_denial(binary)
    check(binary)
