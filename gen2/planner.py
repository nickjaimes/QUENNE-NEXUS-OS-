"""Deterministic, conservative workload planning; no privileged scheduling."""
import json
import math
from pathlib import Path

MIB = 1024 ** 2
STRATEGIES = ("fast", "balanced", "quality")

class PlanningError(Exception):
    """No feasible plan or invalid policy input."""

def validate_profiles(profiles, allowed):
    if not isinstance(profiles, dict) or len(profiles) > 64:
        raise PlanningError("Profiles must be a mapping of at most 64 model identifiers.")
    result = {}
    for name, profile in profiles.items():
        if name not in allowed or not isinstance(profile, dict) or set(profile) != {"estimated_memory_mib", "quality_rank"}:
            raise PlanningError("Every profile must match an explicitly allowlisted model and contain exactly the two profile fields.")
        memory, quality = profile["estimated_memory_mib"], profile["quality_rank"]
        if type(memory) is not int or not 128 <= memory <= 1048576 or type(quality) is not int or not 1 <= quality <= 5:
            raise PlanningError("Memory estimate must be 128–1048576 MiB; quality rank must be integer 1–5.")
        result[name] = dict(profile)
    return result

def load_profiles(path, allowed):
    if path is None:
        return {}
    with Path(path).open("rb") as file:
        raw = file.read(65537)
    if len(raw) > 65536:
        raise PlanningError("Profiles file exceeds 64 KiB.")
    return validate_profiles(json.loads(raw), allowed)

def cpu_limit(sample):
    cpu = sample.get("cpu_percent")
    if type(cpu) not in (int, float) or not math.isfinite(cpu) or not 0 <= cpu <= 100:
        raise PlanningError("CPU utilization unavailable; collect two telemetry samples and try again.")
    if cpu >= 90:
        raise PlanningError("CPU pressure is at least 90%; adaptive work is deferred.")
    return 100 if cpu >= 75 else 250 if cpu >= 50 else 1000

def memory_budget(sample):
    memory = sample.get("memory", {})
    total, available = memory.get("total_bytes"), memory.get("available_bytes")
    if type(total) is not int or type(available) is not int or not 0 <= available <= total or total <= 0:
        raise PlanningError("Memory telemetry unavailable; adaptive model routing is deferred.")
    reserve = max(1024*MIB, (total+4)//5)
    return max(0, (available-reserve)//MIB), (reserve+MIB-1)//MIB

def cpu_plan(sample, requested):
    if type(requested) is not int or not 100 <= requested <= 1000:
        raise PlanningError("Requested CPU trial must be 100–1000 integer ms.")
    cap = cpu_limit(sample)
    duration = min(requested, cap)
    return {"milliseconds": duration}, {
        "kind":"cpu", "requested_ms": requested, "approved_ms": duration,
        "observed_cpu_percent":sample["cpu_percent"], "policy":"adaptive-v1",
        "reason":f"CPU pressure allows at most {cap} ms; approved duration is {duration} ms."
    }

def model_plan(sample, profiles, installed, strategy):
    if strategy not in STRATEGIES:
        raise PlanningError("Choose fast, balanced, or quality.")
    cpu_limit(sample)
    budget, reserve = memory_budget(sample)
    candidates = [(n, p) for n,p in profiles.items()
                  if n in installed and p["estimated_memory_mib"] <= budget]
    if not candidates:
        raise PlanningError("No installed, profiled, allowlisted model fits the measured memory headroom.")
    if strategy == "fast":
        key = lambda item: (item[1]["estimated_memory_mib"], -item[1]["quality_rank"], item[0])
    elif strategy == "quality":
        key = lambda item: (-item[1]["quality_rank"], item[1]["estimated_memory_mib"], item[0])
    else:
        # Integer score trades one quality point against each 2 GiB of estimated memory.
        key = lambda item: (item[1]["estimated_memory_mib"]-2048*item[1]["quality_rank"], item[0])
    name, p = min(candidates, key=key)
    return name, {
        "kind":"model", "strategy":strategy, "model":name,
        "estimated_memory_mib":p["estimated_memory_mib"], "quality_rank":p["quality_rank"],
        "available_budget_mib":budget, "reserved_mib":reserve,
        "observed_cpu_percent":sample["cpu_percent"], "eligible_profiles":len(candidates),
        "policy":"adaptive-v1",
        "reason":"Selected by operator-provided memory estimate and quality rank, not measured model performance."
    }

def recheck(sample, guard):
    """Abort rather than silently changing an approved operation."""
    cap = cpu_limit(sample)
    if guard["kind"] == "cpu":
        if guard["approved_ms"] > cap:
            raise PlanningError("CPU pressure increased; approved duration no longer fits. Replan.")
    elif guard["kind"] == "model":
        budget, _ = memory_budget(sample)
        if guard["estimated_memory_mib"] > budget:
            raise PlanningError("Available memory declined; approved model no longer fits. Replan.")
    else:
        raise PlanningError("Unrecognized adaptive guard.")
