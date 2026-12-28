"""GEN III Beta 3: deterministic, bounded, approval-gated four-engine signal fusion."""
import argparse
import copy
import hmac
import json
import math
import sys
import threading
import time
import uuid
from hypercore import integer
from virtual_engines import execute_kernel,exact
from virtual_quadra import digest

VERSION="0.3.0-beta.3"
# Caps are work units, not measured energy, throughput or latency targets.
CAPS={"economy":(256,40,2),"balanced":(1024,100,3),"detail":(4096,250,5)}
def checked(p):
    exact(p,("signal_a","signal_b","profile","seed"))
    profile=p["profile"]
    if not isinstance(profile,str) or profile not in CAPS:raise ValueError("Unknown resource profile.")
    return {"signal_a":integer(p["signal_a"],0,100),"signal_b":integer(p["signal_b"],0,100),
            "profile":profile,"seed":integer(p["seed"],0,2**31-1)}

def half_up(x):return math.floor(x+.5)

def run_fusion(p,clock=time.monotonic,check=lambda:None):
    """Pure, fixed four-stage pipeline. No arbitrary graph or external execution."""
    p=checked(p);stages=[];start=clock()
    def call(name,op,params):
        check();tick=clock();out=execute_kernel(op,params)
        stages.append({"engine":name,"operation":op,"parameters":params,"result":out,
                       "elapsed_seconds":round(clock()-tick,9)})
        return out
    # Smooth two nonnegative sensor channels; normalized integer result.
    b=call("binary","binary.matmul",{"left":[[3,1],[1,3]],"right":[[p["signal_a"]],[p["signal_b"]]]})
    a,c=[half_up(row[0]/4) for row in b["matrix"]]
    contrast=abs(a-c);high=contrast>=25
    shots_cap,steps_cap,qubits_cap=CAPS[p["profile"]]
    shots,steps,qubits=(shots_cap,steps_cap,qubits_cap) if high else (shots_cap//2,steps_cap//2,2)
    mix=30 if high else 45
    route={"branch":"high_contrast" if high else "low_contrast","contrast":contrast,"threshold":25,
           "profile":p["profile"],"shots":shots,"steps":steps,"qubits":qubits,"mix_deg":mix,
           "shots_cap":shots_cap,"steps_cap":steps_cap,"qubits_cap":qubits_cap}
    o=call("photonic","photonic.interferometer",{"inputs":[[10*a,0],[10*c,0]],
           "stages":[{"a":0,"b":1,"mix_deg":mix,"phase_deg":0}]})
    pa,pb=o["intensities"];power=pa+pb
    ratio=min(1,max(0,pb/power)) if power>0 else 0
    # Quantized encoding of optical output ratio in the simulated all-ones probability.
    angle=half_up(2*math.degrees(math.asin(math.sqrt(ratio))))
    q=call("quantum","quantum.entangle",{"qubits":qubits,"angle_deg":angle,"shots":shots,"seed":p["seed"]})
    prob=q["probabilities"]["1"*qubits]
    strength=max(a,c)
    drives=[half_up(strength*(1-prob)),half_up(strength*prob)]
    n=call("neuromorphic","neuromorphic.spiking_network",{"drives":drives,"weights":[[0,0],[80,0]],"steps":steps})
    check()
    return {"version":VERSION,"inputs":p,"route":route,"transfers":{"binary_to_photonic":[a,c],
            "photonic_to_quantum":{"port_b_power_fraction":ratio,"angle_deg":angle},
            "quantum_to_neuromorphic":{"all_ones_probability":prob,"drives":drives}},
            "stages":stages,"summary":{"spike_counts":n["spike_counts"],"optical_power_residual":o["power_residual"],
            "quantum_probability_sum":q["probability_sum"]},"wall_seconds":round(clock()-start,9),
            "backend":"local_cpu","physical_acceleration_verified":False,"distributed_execution":False,
            "speedup_verified":False}

class FusionController:
    """Single-use approval binds inputs and the fixed adaptive policy, not arbitrary code."""
    def __init__(self,clock=time.monotonic,wall=time.time):
        self.clock=clock;self.wall=wall;self.lock=threading.Lock();self.plan=None;self.spent=False;self.token=None
    def propose(self,params):
        p=checked(params)
        with self.lock:
            if self.plan is not None:raise ValueError("One proposal per controller.")
            now=self.wall()
            self.plan={"version":VERSION,"proposal_id":str(uuid.uuid4()),"expires_at":now+60,
                       "inputs":p,"policy":{"contrast_threshold":25,"caps":list(CAPS[p["profile"]]),
                       "stages":["binary","photonic","quantum","neuromorphic"],"automatic_retry":False},
                       "execution_authorized":False}
            self.deadline=self.clock()+60;self.token=digest(self.plan)
            return dict(copy.deepcopy(self.plan),approval_digest=self.token)
    def execute(self,token):
        with self.lock:
            if self.plan is None or self.spent:raise ValueError("No unused proposal.")
            if not isinstance(token,str) or not token.isascii() or not hmac.compare_digest(token,self.token):
                raise ValueError("Approval digest mismatch.")
            if self.clock()>=self.deadline:raise ValueError("Approval expired.")
            self.spent=True;p=copy.deepcopy(self.plan["inputs"])
        def check():
            if self.clock()>=self.deadline:raise ValueError("Approval expired before pipeline completion.")
        return {**run_fusion(p,self.clock,check),"approval_digest":self.token,"proposal_id":self.plan["proposal_id"]}

def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument("--input",required=True)
    args=parser.parse_args(argv)
    try:
        with open(args.input,"rb") as f:raw=f.read(65537)
        if len(raw)>65536:raise ValueError("Input file too large.")
        c=FusionController();plan=c.propose(json.loads(raw));print(json.dumps(plan,indent=2),flush=True)
        token=input("Type the full approval digest to run the fixed local pipeline: ").strip()
        print(json.dumps(c.execute(token),indent=2),flush=True);return 0
    except (OSError,ValueError,EOFError) as e:parser.error(str(e))
if __name__=="__main__":sys.exit(main())
