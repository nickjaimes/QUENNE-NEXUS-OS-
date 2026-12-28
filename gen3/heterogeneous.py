"""Exact-model placement using declared profiles and optional observed hardware hints."""
import math
from planner import cpu_limit, memory_budget, PlanningError

STRATEGIES=("balanced","energy","gpu_hint","accelerator_hint")

def model_candidate(n,enrolled,job,now):
    """Return exact eligible profile and ranking, or None. Never attests acceleration."""
    try:
        if not enrolled.get("allow_inference") or not n["online"] or n["busy"] or not 0<=now-n["observed_at"]<=30:
            return None
        cpu_limit(n)
        budget,_=memory_budget({"memory":{"total_bytes":n["total_memory_bytes"],
                                          "available_bytes":n["available_memory_bytes"]}})
        profile=n["model_profiles"].get(job["model"])
        if not profile or profile["estimated_memory_mib"]>budget:return None
        mem=profile["estimated_memory_mib"];rank=profile["quality_rank"]
        power=n.get("package_power_w")
        hints=n.get("kernel_device_hint_counts") or {}
        strategy=job["strategy"]
        if strategy=="energy":
            if type(power) not in (int,float) or not math.isfinite(power) or not 0<=power<=100000:return None
            score=(power,n["cpu_percent"],budget-mem,n["id"])
        elif strategy in ("gpu_hint","accelerator_hint"):
            key="drm_render" if strategy=="gpu_hint" else "compute_accelerator"
            if type(hints.get(key)) is not int or not 1<=hints[key]<=32:return None
            score=(n["cpu_percent"],budget-mem,n["id"])
        else:
            score=(n["cpu_percent"],budget-mem,n["id"])
        return {"score":score,"estimated_memory_mib":mem,"quality_rank":rank,
                "available_budget_mib":budget,"observed_package_power_w":power,
                "kernel_device_hint_counts":dict(hints),"accelerator_execution_verified":False,
                "offline_verified":False}
    except (KeyError,TypeError,ValueError,PlanningError):
        return None

def model_preflight(n,enrolled,p,now):
    current=model_candidate(n,enrolled,p,now)
    return bool(current and all(current[k]==p[k] for k in ("estimated_memory_mib","quality_rank")))
