"""Tiny supervised linear model trained from deterministic synthetic examples."""


def _fit_weights():
    """Fit a linear regression by gradient descent on synthetic placement outcomes."""
    rows = []
    for cpu in range(10, 81, 5):
        for memory in range(10, 81, 5):
            for gap in range(0, 81, 10):
                # Synthetic target represents successful-placement utility.
                target = max(0.0, min(100.0, 0.55 * (100 - cpu) + 0.30 * (100 - memory) + 0.15 * gap))
                rows.append(([1.0, cpu / 100, memory / 100, gap / 100], target / 100))
    weights = [0.0, 0.0, 0.0, 0.0]
    rate = 0.08
    for _ in range(1200):
        gradients = [0.0] * len(weights)
        for features, target in rows:
            error = sum(w * x for w, x in zip(weights, features)) - target
            for index, feature in enumerate(features):
                gradients[index] += error * feature / len(rows)
        weights = [w - rate * grad for w, grad in zip(weights, gradients)]
    return weights


_WEIGHTS = _fit_weights()

def predict_transfer(telemetry: dict) -> dict:
    """Rank eligible receivers using projected CPU and memory after a transfer."""
    vms = telemetry["vms"]
    source = max(vms, key=lambda vm: vm["cpu_percent"])
    if source["cpu_percent"] < 80 and source["memory_percent"] < 85:
        return {"action": "hold", "reason": "No VM crossed a thirst threshold."}

    # The workload's observed CPU cost is estimated from its current share.
    estimated_cpu = min(20, max(5, round(source["cpu_percent"] * 0.20)))
    candidates = []
    for vm in vms:
        if vm["id"] == source["id"]:
            continue
        projected_cpu = vm["cpu_percent"] + estimated_cpu
        projected_memory = vm["memory_percent"] + 12
        headroom_gap = source["cpu_percent"] - vm["cpu_percent"]
        if headroom_gap >= 20 and projected_cpu <= 70 and projected_memory <= 80:
            features = [1.0, projected_cpu / 100, projected_memory / 100, headroom_gap / 100]
            score = max(0.0, min(1.0, sum(w * x for w, x in zip(_WEIGHTS, features)))) * 100
            candidates.append((score, vm, projected_cpu, projected_memory))
    if not candidates:
        return {"action": "hold", "source_vm": source["id"], "reason": "No receiver satisfies headroom limits."}
    score, target, projected_cpu, projected_memory = max(candidates, key=lambda item: item[0])
    return {
        "action": "move_workload", "source_vm": source["id"], "target_vm": target["id"],
        "estimated_cpu_cost": estimated_cpu, "projected_target_cpu": projected_cpu,
        "projected_target_memory": projected_memory, "confidence": round(min(0.99, score / 100), 2),
        "model": "synthetic-linear-regression-v1",
        "reason": "Thirsty VM has a safe receiver with spare CPU and memory headroom.",
    }
