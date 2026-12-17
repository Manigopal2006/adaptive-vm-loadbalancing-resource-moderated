# VM-SIM: isolated VM load-balancing demo

This project simulates three VMs as separate workload processes inside one container. Synthetic telemetry feeds a lightweight predictive scorer; a local RAG step retrieves `policies/load_balancing.md`; the Python MCP stdio server exposes `apply_recommendation`; and `heuristic_system.py` writes reviewable plan files to a Docker-managed volume. It never reads host telemetry, starts guest VMs, or applies a migration.

## Run it

All project commands use the visible `VM-SIM>` prefix and run in Docker:

```text
VM-SIM> docker build -t vm-loadbalancing-sim:local .
VM-SIM> docker volume create vm-sim-artifacts
VM-SIM> docker run --rm -it --cpus=2 --memory=1g --pids-limit=64 --read-only --cap-drop=ALL --security-opt=no-new-privileges vm-loadbalancing-sim:local
VM-SIM> docker run --rm --read-only --cap-drop=ALL --security-opt=no-new-privileges -v vm-sim-artifacts:/var/lib/vm-sim/artifacts vm-loadbalancing-sim:local simulate
VM-SIM> docker run --rm --read-only --cap-drop=ALL --security-opt=no-new-privileges vm-loadbalancing-sim:local help
VM-SIM> docker run --rm -it --cpus=2 --memory=1g --pids-limit=64 --read-only --cap-drop=ALL --security-opt=no-new-privileges vm-loadbalancing-sim:local hud --duration 60
VM-SIM> docker run --rm -it --cpus=2 --memory=1g --pids-limit=64 --read-only --cap-drop=ALL --security-opt=no-new-privileges vm-loadbalancing-sim:local experiment --baseline 5 --duration 15
```

The `VM-SIM>` text is a label, not shell syntax; enter the command after it. The no-command `docker run -it` opens an in-terminal menu with the HUD, isolation experiment, balancer demo, help, and exit choices. `hud` starts three temporary workers: a CPU-bound random-bit generator, a CPU-bound reversible text transform, and a low-activity sentinel. The display refreshes every second and Ctrl-C stops the workers and returns to the menu. `experiment` samples an idle baseline, then runs the random-bit worker on `vm-a` while `vm-b` and `vm-c` remain low-activity controls.

The Python CLI checks `VM_SIM_CONTAINER=1`, and the artifact writer rejects any output path except `/var/lib/vm-sim/artifacts`. The workload runner is bounded by the requested duration and the example Docker CPU, memory, and process limits. These are logical VMs represented by processes sharing one kernel; the HUD reports each worker's process CPU and RSS, not guest VM metrics. Cross-impact differences are observational correlations and do not prove that one VM caused a change in another.

Inspect generated files while remaining in Docker:

```text
VM-SIM> docker run --rm --read-only --cap-drop=ALL --security-opt=no-new-privileges -v vm-sim-artifacts:/var/lib/vm-sim/artifacts --entrypoint sh vm-loadbalancing-sim:local -c 'ls -l /var/lib/vm-sim/artifacts && cat /var/lib/vm-sim/artifacts/latest_plan.json'
```

Files persist in the Docker named volume `vm-sim-artifacts`; they are not written into the repository or a host bind mount. The generated `.bat` and executable `.command` only print the simulated plan. macOS uses executable shell scripts (`.command`); a Windows `.exe` is not a macOS executable format.

## Components

- `telemetry.py`: deterministic synthetic CPU/memory readings.
- `model.py`: transparent predictive ranking and headroom guardrails.
- `rag.py`: local policy retrieval with no network dependency.
- `mcp_server.py`: MCP JSON-RPC stdio server and heuristic tool.
- `heuristic_system.py`: container-only `.bat`, `.command`, and JSON report writer.
- `workloads.py` and `monitor.py`: temporary RNG/encryption workloads, Linux `/proc` sampling, terminal HUD, and baseline/control experiment.

The image runs as an unprivileged user, drops Linux capabilities, uses a read-only root filesystem, and has no Docker socket or host directory mounted into it. The named artifact volume is the only persistent writable location. The encryption/decryption loop is a CPU workload demonstration using a reversible SHA-256-derived XOR stream; it is not secure encryption.
