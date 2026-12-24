"""Fixed, trusted workload only; not a sandbox for arbitrary code."""
import json
import resource
import sys
import time

def main():
    if len(sys.argv)!=2 or not sys.argv[1].isdigit():
        raise SystemExit(2)
    milliseconds=int(sys.argv[1])
    if not 100<=milliseconds<=1000:
        raise SystemExit(2)
    resource.setrlimit(resource.RLIMIT_CPU,(2,2))
    resource.setrlimit(resource.RLIMIT_AS,(256*1024**2,256*1024**2))
    resource.setrlimit(resource.RLIMIT_CORE,(0,0))
    resource.setrlimit(resource.RLIMIT_FSIZE,(0,0))
    start=time.monotonic()
    deadline=start+milliseconds/1000
    n=0
    while time.monotonic()<deadline:
        n+=1
    elapsed=time.monotonic()-start
    print(json.dumps({"iterations":n,"elapsed_ms":round(elapsed*1000,2),
         "iterations_per_second":round(n/elapsed),"execution_mode":"measured_local",
         "benchmark":"python-loop-demo","worker":"resource-limited-subprocess",
         "note":"Fixed interpreter loop; not a comparative processor benchmark."}),flush=True)
if __name__=="__main__":main()
