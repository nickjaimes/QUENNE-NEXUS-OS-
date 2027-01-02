"""Reproducible local measured proposal plus explicit adverse-route challenge."""
import argparse,copy,json
from pathlib import Path
import multiworkload_intelligence as mw
import performance_memory as pm

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--db",required=True);p.add_argument("--output",required=True);p.add_argument("--profile")
    args=p.parse_args()
    baseline=pm.read(args.profile) if args.profile else mw.calibrate()
    with pm.Memory(args.db,create=True) as m:
        m.initialize(baseline)
        proposal=m.propose(mw.calibrate())
        lifecycle={"measured_recalibration_version":proposal["version"],"promotion_exercised":False,"rollback_exercised":False}
        if proposal["eligible"]:
            m.promote(proposal["version"],proposal["approval"]);lifecycle["promotion_exercised"]=True
            m.monitor();m.rollback(m.rollback_preview()["approval"]);lifecycle["rollback_exercised"]=True
        # Deliberately change a fast specialized route to the general implementation to test rejection.
        challenge=copy.deepcopy(baseline);key="probability:16"
        challenge["payload"]["choices"][key]=next(x for x in mw.METHODS if x!=challenge["payload"]["choices"][key])
        challenge["digest"]=mw.digest(challenge["payload"])
        c=m.propose(challenge)
        result=m.run("probability",[0,60,90,180])
    with pm.Memory(args.db) as m:status=m.status()
    report={"schema":"quenne-performance-memory-evidence-v1","environment":baseline["payload"]["environment"],
            "lifecycle":lifecycle,"challenge":{"version":c["version"],"context":key,"description":"Deliberately reversed baseline route; measured, not a natural recalibration."},
            "reopened_execution":result,"status":status,
            "limitations":["Disposable local SQLite database, not production deployment.","Synthetic CPU-only numerical batches; no accelerator, energy or cross-hardware measurement.","Timing excludes independent oracle and persistence overhead; no end-to-end speed guarantee.","Approval hashes bind local actions but are not identity credentials; event chain is not tamper-proof against a database administrator.","Automatic promotion and rollback are disabled. Lifecycle tests use separately identified fault-injected gates."]}
    with Path(args.output).open("x") as f:json.dump(report,f,indent=2,allow_nan=False);f.write("\n")
if __name__=="__main__":main()
