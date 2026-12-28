"""Opt-in local target evidence; no remote mesh, downloads or privileged changes."""
import argparse
import json
import platform
import sys
import time
from engine import Engine, OllamaAdapter
from hardware import Hardware
from telemetry import Telemetry
from package import VERSION

def approved_observation(engine, operation, params, deadline_seconds):
    # This CLI is itself the local operator's explicit authorization.
    proposal = engine.propose(operation, params)
    engine.approve(proposal["id"], proposal["digest"])
    end = time.monotonic() + deadline_seconds
    while time.monotonic() < end:
        job = engine.get_job(proposal["id"])
        if job["state"] in engine.terminal:
            return {"state": job["state"], "result": job.get("result")}
        time.sleep(0.05)
    engine.cancel(proposal["id"])
    return {"state": "TIMEOUT", "result": None}

def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run", action="store_true", required=True,
                        help="Explicitly approve one bounded local CPU test.")
    parser.add_argument("--model", help="Exact installed Ollama model; additionally requires --approve-model.")
    parser.add_argument("--approve-model", action="store_true",
                        help="Authorize one fixed non-sensitive benchmark prompt to configured loopback backend.")
    args = parser.parse_args(argv)
    if bool(args.model) != args.approve_model:
        parser.error("--model and --approve-model must be used together.")
    if platform.system() != "Linux":
        parser.error("Target validation requires Linux.")
    engine = Engine(Telemetry(), OllamaAdapter([args.model] if args.model else []))
    try:
        report = {"schema": "quenne-target-evidence-v1", "version": VERSION,
                  "platform": platform.system(), "architecture": platform.machine(),
                  "python": platform.python_version(), "kernel": platform.release(),
                  "cpu": approved_observation(engine, "cpu_trial", {"milliseconds":100}, 8),
                  "hardware_hints": Hardware().sample(),
                  "model": {"state": "NOT_REQUESTED"},
                  "offline_backend_verified": False,
                  "physical_accelerator_execution_verified": False,
                  "stable_release_certified": False}
        if args.model:
            # No prompt or inference output is persisted by this command.
            report["model"] = approved_observation(engine, "model_benchmark", {"model":args.model}, 75)
        print(json.dumps(report, indent=2, allow_nan=False))
        return 0 if report["cpu"]["state"] == "COMPLETED" and report["model"]["state"] in ("COMPLETED","NOT_REQUESTED") else 1
    finally:
        engine.close()

if __name__ == "__main__":
    sys.exit(main())
