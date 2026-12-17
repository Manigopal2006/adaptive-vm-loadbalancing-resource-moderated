"""Live per-process resource HUD and a simple baseline/treatment experiment."""

from __future__ import annotations

import os
import subprocess
import sys
import time
from collections import defaultdict


TICK_RATE = os.sysconf(os.sysconf_names["SC_CLK_TCK"])
VM_NAMES = ("vm-a", "vm-b", "vm-c")


def _proc_sample(pid: int) -> tuple[float, float] | None:
    """Return CPU percent of one core and RSS MiB from Linux procfs."""
    try:
        stat = open(f"/proc/{pid}/stat", encoding="utf-8").read().rsplit(")", 1)[1].split()
        cpu_seconds = (int(stat[11]) + int(stat[12])) / TICK_RATE
        status = open(f"/proc/{pid}/status", encoding="utf-8").read()
        rss_kb = int(next(line.split()[1] for line in status.splitlines() if line.startswith("VmRSS:")))
        return cpu_seconds, rss_kb / 1024
    except (OSError, ValueError, StopIteration, IndexError):
        return None


class WorkloadSet:
    def __init__(self):
        self.processes: dict[str, subprocess.Popen] = {}

    def start(self, vm: str, mode: str, duration: int) -> None:
        self.stop(vm)
        process = subprocess.Popen(
            [sys.executable, "-m", "vm_sim.workloads", mode, "--duration", str(duration)],
            stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
        )
        self.processes[vm] = process

    def stop(self, vm: str) -> None:
        process = self.processes.pop(vm, None)
        if process is not None:
            if process.poll() is None:
                process.terminate()
            try:
                process.wait(timeout=2)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait()

    def close(self) -> None:
        for vm in tuple(self.processes):
            self.stop(vm)


class ProcSampler:
    def __init__(self, workloads: WorkloadSet):
        self.workloads = workloads
        self.previous: dict[str, tuple[int, float, float, float]] = {}

    def sample(self) -> dict[str, dict[str, float]]:
        now = time.monotonic()
        metrics = {}
        for vm in VM_NAMES:
            process = self.workloads.processes.get(vm)
            pair = _proc_sample(process.pid) if process and process.poll() is None else None
            cpu_percent, rss_mb = 0.0, 0.0
            if pair:
                cpu_seconds, rss_mb = pair
                prev = self.previous.get(vm)
                if prev and prev[0] == process.pid and now > prev[1]:
                    cpu_percent = max(0.0, 100 * (cpu_seconds - prev[2]) / (now - prev[1]))
                self.previous[vm] = (process.pid, now, cpu_seconds, rss_mb)
            metrics[vm] = {"cpu": cpu_percent, "rss": rss_mb}
        return metrics


def _draw(metrics: dict, elapsed: float, phase: str, tty: bool) -> None:
    lines = [
        "VM-SIM RESOURCE HUD  |  synthetic process telemetry  |  Ctrl-C to stop",
        f"Phase: {phase:<12} Elapsed: {elapsed:5.1f}s",
        "SIMULATED VM   TASK          PROCESS CPU      RSS",
    ]
    modes = {"vm-a": "RNG", "vm-b": "ENCRYPT/DECRYPT", "vm-c": "SENTINEL"}
    for vm in VM_NAMES:
        row = metrics[vm]
        lines.append(f"{vm:<14} {modes.get(vm, 'IDLE'):<14} {row['cpu']:7.1f}%       {row['rss']:6.1f} MiB")
    lines.append("CPU is percent of one container core; RSS is worker-process resident memory.")
    lines.append("These are simulated VMs sharing one container kernel, not guest VM measurements.")
    if tty:
        sys.stdout.write("\033[2J\033[H" + "\n".join(lines) + "\n")
    else:
        print("\n".join(lines), flush=True)


def run_hud(duration: int) -> None:
    workloads = WorkloadSet()
    sampler = ProcSampler(workloads)
    start = time.monotonic()
    workloads.start("vm-a", "rng", duration)
    workloads.start("vm-b", "crypto", duration)
    workloads.start("vm-c", "sentinel", duration)
    try:
        while time.monotonic() - start < duration:
            metrics = sampler.sample()
            _draw(metrics, time.monotonic() - start, "LIVE", sys.stdout.isatty())
            time.sleep(1)
    except KeyboardInterrupt:
        print("\nVM-SIM HUD stopped by user.")
    finally:
        workloads.close()


def run_isolation_experiment(baseline_seconds: int, loaded_seconds: int) -> None:
    workloads = WorkloadSet()
    sampler = ProcSampler(workloads)
    history = defaultdict(lambda: {"cpu": [], "rss": []})
    total = baseline_seconds + loaded_seconds
    workloads.start("vm-a", "sentinel", total)
    workloads.start("vm-b", "sentinel", total)
    workloads.start("vm-c", "sentinel", total)
    started = time.monotonic()
    loaded = False
    try:
        while time.monotonic() - started < total:
            elapsed = time.monotonic() - started
            phase = "BASELINE" if elapsed < baseline_seconds else "VM-A LOADED"
            if elapsed >= baseline_seconds and not loaded:
                # Replace only VM-A's idle sentinel with RNG; B and C stay as controls.
                workloads.start("vm-a", "rng", loaded_seconds)
                loaded = True
            metrics = sampler.sample()
            for vm, row in metrics.items():
                if elapsed >= baseline_seconds:
                    history[vm]["cpu"].append(row["cpu"])
                    history[vm]["rss"].append(row["rss"])
            _draw(metrics, elapsed, phase, sys.stdout.isatty())
            time.sleep(1)
    except KeyboardInterrupt:
        print("\nExperiment interrupted; summarizing collected samples.")
    finally:
        workloads.close()
    print("\nVM-SIM EXPERIMENT SUMMARY (loaded phase)")
    for vm in VM_NAMES:
        cpu_values = history[vm]["cpu"]
        rss_values = history[vm]["rss"]
        mean_cpu = sum(cpu_values) / len(cpu_values) if cpu_values else 0.0
        mean_rss = sum(rss_values) / len(rss_values) if rss_values else 0.0
        print(f"{vm}: mean worker CPU {mean_cpu:.1f}% of one core; mean worker RSS {mean_rss:.1f} MiB; samples={len(cpu_values)}")
    print("Compare vm-b/vm-c control processes against vm-a. Observed changes are container-level correlation, not proof of VM-to-VM causation.")
