"""Bounded CPU-native and virtual QUADRA-EDGE mathematical kernels.

These are software computations, not accelerator drivers or hardware measurements.
"""
import cmath
import math
import random
from hypercore import integer

DEG=math.pi/180
OPERATIONS={
    "binary.matmul":"binary",
    "quantum.entangle":"quantum",
    "photonic.interferometer":"photonic",
    "neuromorphic.spiking_network":"neuromorphic",
}

def exact(p,keys):
    if not isinstance(p,dict) or set(p)!=set(keys):
        raise ValueError("Unexpected or missing engine parameters.")

def vector(v,lo,hi,max_len=16):
    if not isinstance(v,list) or not 1<=len(v)<=max_len:
        raise ValueError("Invalid vector length.")
    return [integer(x,lo,hi) for x in v]

def matrix(m,lo,hi,max_len=16):
    if not isinstance(m,list) or not 1<=len(m)<=max_len:
        raise ValueError("Invalid matrix rows.")
    rows=[vector(row,lo,hi,max_len) for row in m]
    if any(len(row)!=len(rows[0]) for row in rows):
        raise ValueError("Matrix rows must have equal length.")
    return rows

def validate(op,p):
    if op=="binary.matmul":
        exact(p,("left","right"))
        a=matrix(p["left"],-10000,10000)
        b=matrix(p["right"],-10000,10000)
        if len(a[0])!=len(b):raise ValueError("Incompatible matrix dimensions.")
        return {"left":a,"right":b}
    if op=="quantum.entangle":
        exact(p,("qubits","angle_deg","shots","seed"))
        return {"qubits":integer(p["qubits"],2,5),"angle_deg":integer(p["angle_deg"],0,180),
                "shots":integer(p["shots"],1,4096),"seed":integer(p["seed"],0,2**31-1)}
    if op=="photonic.interferometer":
        exact(p,("inputs","stages"))
        # Input [real,imag] in milli-amplitude units; pairwise lossless interferometers.
        inputs=matrix(p["inputs"],-1000,1000,8)
        if len(inputs)<2 or any(len(x)!=2 for x in inputs):raise ValueError("Expected 2–8 complex input pairs.")
        stages=p["stages"]
        if not isinstance(stages,list) or not 1<=len(stages)<=32:raise ValueError("Expected 1–32 optical stages.")
        result=[]
        for s in stages:
            exact(s,("a","b","mix_deg","phase_deg"))
            a=integer(s["a"],0,len(inputs)-1);b=integer(s["b"],0,len(inputs)-1)
            if a==b:raise ValueError("Optical stage needs two distinct channels.")
            result.append({"a":a,"b":b,"mix_deg":integer(s["mix_deg"],0,90),
                           "phase_deg":integer(s["phase_deg"],-180,180)})
        return {"inputs":inputs,"stages":result}
    if op=="neuromorphic.spiking_network":
        exact(p,("drives","weights","steps"))
        drives=vector(p["drives"],0,100,8);weights=matrix(p["weights"],-100,100,8)
        if len(weights)!=len(drives) or any(len(row)!=len(drives) for row in weights):
            raise ValueError("Expected one square weight matrix for all neurons.")
        return {"drives":drives,"weights":weights,"steps":integer(p["steps"],10,500)}
    raise ValueError("Unknown workload operation.")

def binary(p):
    a,b=p["left"],p["right"]
    return {"matrix":[[sum(x*y for x,y in zip(row,col)) for col in zip(*b)] for row in a],
            "scalar_products":len(a)*len(a[0])*len(b[0]),"mode":"native_cpu_exact_integer_matrix"}

def quantum(p):
    n=p["qubits"];theta=p["angle_deg"]*DEG
    state=[0j]*(2**n)
    # Ry on qubit 0, then CNOT from qubit 0 to each target.
    state[0]=complex(math.cos(theta/2));state[1]=complex(math.sin(theta/2))
    for target in range(1,n):
        for i in range(len(state)):
            if i&1 and not i&(1<<target):
                j=i|(1<<target);state[i],state[j]=state[j],state[i]
    probs=[abs(x)**2 for x in state]
    counts={}
    for i in random.Random(p["seed"]).choices(range(len(state)),weights=probs,k=p["shots"]):
        key=format(i,f"0{n}b");counts[key]=counts.get(key,0)+1
    return {"mode":"classical_statevector_simulation","qubits":n,"shots":p["shots"],
            "probabilities":{format(i,f"0{n}b"):round(x,12) for i,x in enumerate(probs)},
            "counts":counts,"probability_sum":round(sum(probs),12),"physical_quantum_hardware":False}

def photonic(p):
    field=[complex(r,i)/1000 for r,i in p["inputs"]]
    before=sum(abs(z)**2 for z in field)
    # Ideal lossless two-port unitary: R(mix) with a relative phase on input b.
    for s in p["stages"]:
        a,b=s["a"],s["b"]
        x,y=field[a],field[b]*cmath.exp(1j*s["phase_deg"]*DEG)
        c=math.cos(s["mix_deg"]*DEG);t=math.sin(s["mix_deg"]*DEG)
        field[a],field[b]=c*x+t*y,-t*x+c*y
    after=sum(abs(z)**2 for z in field)
    return {"mode":"classical_ideal_coherent_optical_mesh_simulation",
            "fields":[[round(z.real,12),round(z.imag,12)] for z in field],
            "intensities":[round(abs(z)**2,12) for z in field],
            "input_normalized_power":round(before,12),"output_normalized_power":round(after,12),
            "power_residual":round(after-before,12),"physical_photonic_hardware":False}

def neuromorphic(p):
    drives,weights=p["drives"],p["weights"];n=len(drives)
    voltage=[0.0]*n;previous=[0]*n;spikes=[[] for _ in range(n)]
    # Synchronous discrete steps, one-step delayed recurrent synapses; no training.
    for step in range(p["steps"]):
        emitted=[0]*n
        for i in range(n):
            voltage[i]=max(0.0,.85*voltage[i]+drives[i]/100+
                           sum(w*s for w,s in zip(weights[i],previous))/100)
            if voltage[i]>=1:
                emitted[i]=1;spikes[i].append(step);voltage[i]=0
        previous=emitted
    return {"mode":"classical_discrete_leaky_integrate_and_fire_network",
            "spike_steps":spikes,"spike_counts":[len(x) for x in spikes],
            "steps":p["steps"],"neurons":n,"decay":.85,"threshold":1,
            "physical_neuromorphic_hardware":False}

_KERNELS={"binary.matmul":binary,"quantum.entangle":quantum,
          "photonic.interferometer":photonic,"neuromorphic.spiking_network":neuromorphic}

def execute_kernel(op,params):
    """Pure bounded function call after strict typed validation."""
    return _KERNELS[op](validate(op,params)) if op in _KERNELS else validate(op,params)
