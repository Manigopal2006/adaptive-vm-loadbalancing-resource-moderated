"""Deterministic synthetic resource telemetry for isolated demos."""

def sample_telemetry() -> dict:
    return {
        "timestamp": "simulation",
        "vms": [
            {"id": "vm-thirsty", "cpu_percent": 91, "memory_percent": 72, "workload_units": 28},
            {"id": "vm-headroom", "cpu_percent": 24, "memory_percent": 38, "workload_units": 12},
            {"id": "vm-steady", "cpu_percent": 54, "memory_percent": 61, "workload_units": 18},
        ],
    }
