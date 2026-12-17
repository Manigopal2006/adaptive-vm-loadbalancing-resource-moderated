"""Bounded synthetic workloads, run as child processes inside the container."""

from __future__ import annotations

import argparse
import hashlib
import random
import time


def run(mode: str, duration: float, seed: int) -> None:
    deadline = time.monotonic() + duration
    rng = random.Random(seed)
    payload = b"VM-SIM temporary demo text | " * 128
    rounds = 0
    if mode == "sentinel":
        while time.monotonic() < deadline:
            time.sleep(0.05)
            rounds += 1
        return
    if mode == "rng":
        while time.monotonic() < deadline:
            rng.getrandbits(4096)
            rounds += 1
        return
    # Demonstration transform only: SHA-256 keystream + XOR, not production crypto.
    while time.monotonic() < deadline:
        key = hashlib.sha256(f"vm-sim-{seed}-{rounds}".encode()).digest()
        encrypted = bytes(value ^ key[i % len(key)] for i, value in enumerate(payload))
        _decrypted = bytes(value ^ key[i % len(key)] for i, value in enumerate(encrypted))
        rounds += 1


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("mode", choices=["rng", "crypto", "sentinel"])
    parser.add_argument("--duration", type=float, required=True)
    parser.add_argument("--seed", type=int, default=1)
    args = parser.parse_args()
    run(args.mode, args.duration, args.seed)


if __name__ == "__main__":
    main()
