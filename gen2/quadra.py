"""Approval-gated four-layer research suite; only binary CPU execution is measured."""
from research import quantum, neuromorphic
from resilience import cpu_trial, WorkerError

LIMITS = {"milliseconds": (100, 1000), "shots": (1, 4096),
          "seed": (0, 2**31-1), "tx_dbm": (-30, 20),
          "length_m": (0, 100000), "loss_db_per_km_tenths": (0, 100),
          "fixed_loss_db": (0, 30), "sensitivity_dbm": (-60, 0),
          "steps": (10, 500), "drive": (0, 100)}

def validate(params):
    if not isinstance(params, dict) or set(params) != set(LIMITS):
        raise ValueError("Expected exact QUADRA research parameters.")
    for key, (lo, hi) in LIMITS.items():
        if type(params[key]) is not int or not lo <= params[key] <= hi:
            raise ValueError("Invalid QUADRA parameter: " + key)
    return dict(params)

def optical(p):
    """Illustrative link budget, not measured signal or throughput."""
    attenuation = p["length_m"] / 1000 * p["loss_db_per_km_tenths"] / 10
    rx = p["tx_dbm"] - attenuation - p["fixed_loss_db"]
    margin = rx - p["sensitivity_dbm"]
    return {"mode": "classical_optical_link_budget_calculation",
            "fiber_loss_db": round(attenuation, 4),
            "received_dbm": round(rx, 4), "margin_db": round(margin, 4),
            "within_assumed_budget": margin >= 0, "physical_photonic_hardware": False}

def run(params, cancel):
    p = validate(params)
    def check():
        if cancel.is_set():
            raise WorkerError("QUADRA cancelled.")
    check()
    binary = cpu_trial(p["milliseconds"], cancel)
    check()
    q = quantum("bell", p["shots"], p["seed"])
    check()
    photon = optical(p)
    check()
    neuron = neuromorphic(p["steps"], p["drive"])
    check()
    return {"mode": "sequential_four_layer_research_suite",
            "binary": {"mode": "measured_local_cpu_trial", "observation": binary},
            "quantum": q, "photonic": photon, "neuromorphic": neuron,
            "physical_hybrid_execution_verified": False,
            "cross_layer_speedup_verified": False}
