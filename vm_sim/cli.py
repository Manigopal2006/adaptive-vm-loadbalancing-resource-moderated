"""Command line entrypoint; all commands require the VM-SIM container."""

from __future__ import annotations

import argparse
import os
import sys

from .pipeline import run_simulation
from .monitor import run_hud, run_isolation_experiment


def show_guide() -> None:
    print("""
VM-SIM CONTAINER CONSOLE
-----------------------
1) Live HUD       Run temporary RNG, encrypt/decrypt, and sentinel workloads.
2) Isolation run  Compare an idle baseline with vm-a under CPU load.
3) Balancer demo  Run the telemetry -> ML -> RAG -> MCP -> heuristic flow.
4) Help           Show command syntax and safety notes.
5) Exit

In the live HUD, press Ctrl-C to stop the workers and return here.
The VMs are simulated processes sharing this container's kernel.
""".strip())


def interactive_menu() -> None:
    while True:
        show_guide()
        try:
            choice = input("\nVM-SIM> Choose 1-5: ").strip()
        except EOFError:
            print("\nNo interactive input; run with Docker's -it options to use this menu.")
            return
        if choice == "1":
            run_hud(60)
        elif choice == "2":
            run_isolation_experiment(5, 15)
        elif choice == "3":
            import json
            from pathlib import Path
            print(json.dumps(run_simulation(Path(os.environ["VM_SIM_ARTIFACT_DIR"])), indent=2))
            input("\nPress Enter to return to the menu...")
        elif choice == "4":
            print("Commands: hud [--duration SECONDS], experiment [--baseline SECONDS] [--duration SECONDS], simulate")
            input("\nPress Enter to return to the menu...")
        elif choice == "5":
            print("VM-SIM session ended.")
            return
        else:
            print("Choose a number from 1 to 5.")


def main() -> None:
    if os.environ.get("VM_SIM_CONTAINER") != "1":
        raise SystemExit("VM-SIM commands must run inside Docker (see README.md).")
    parser = argparse.ArgumentParser(prog="VM-SIM", description="Container-only VM load-balancing simulator")
    commands = parser.add_subparsers(dest="command")
    commands.add_parser("help", help="show commands")
    commands.add_parser("simulate", help="run the telemetry -> ML -> RAG -> MCP demo")
    hud = commands.add_parser("hud", help="launch temporary workloads and the live terminal HUD")
    hud.add_argument("--duration", type=int, default=60, help="run for seconds (default: 60)")
    experiment = commands.add_parser("experiment", help="compare idle baseline with one busy simulated VM")
    experiment.add_argument("--baseline", type=int, default=5, help="baseline seconds (default: 5)")
    experiment.add_argument("--duration", type=int, default=15, help="loaded phase seconds (default: 15)")
    args = parser.parse_args()
    if args.command is None:
        if sys.stdin.isatty() and sys.stdout.isatty():
            interactive_menu()
        else:
            show_guide()
            print("\nUse `docker run -it ... vm-loadbalancing-sim:local` for the interactive menu.")
        return
    if args.command == "help":
        parser.print_help()
        print("\nStart with no command and `docker run -it` to open the interactive console.")
        show_guide()
        return
    if args.command == "simulate":
        import json
        from pathlib import Path
        print(json.dumps(run_simulation(Path(os.environ["VM_SIM_ARTIFACT_DIR"])), indent=2))
    elif args.command == "hud":
        if args.duration < 1:
            parser.error("--duration must be at least 1 second")
        run_hud(args.duration)
    elif args.command == "experiment":
        if args.baseline < 1 or args.duration < 1:
            parser.error("--baseline and --duration must be at least 1 second")
        run_isolation_experiment(args.baseline, args.duration)

