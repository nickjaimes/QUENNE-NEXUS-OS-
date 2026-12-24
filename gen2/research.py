"""Small classical demonstrations; no physical quantum or neuromorphic hardware."""
import math
import random

def quantum(circuit,shots,seed):
    if circuit not in ("bell","ghz") or type(shots) is not int or not 1<=shots<=4096 or type(seed) is not int or not 0<=seed<=2**31-1:
        raise ValueError("Invalid quantum demo parameters.")
    n=2 if circuit=="bell" else 3
    state=[0j]*(2**n);state[0]=1+0j
    # Apply H to qubit 0, then controlled-X from qubit 0 to each other qubit.
    for i in range(0,len(state),2):
        a,b=state[i],state[i+1]
        state[i]=(a+b)/math.sqrt(2);state[i+1]=(a-b)/math.sqrt(2)
    for target in range(1,n):
        for i in range(len(state)):
            if i&1 and not i&(1<<target):
                j=i|(1<<target);state[i],state[j]=state[j],state[i]
    probs=[abs(x)**2 for x in state]
    rng=random.Random(seed);counts={}
    for index in rng.choices(range(len(state)),weights=probs,k=shots):
        key=format(index,f"0{n}b");counts[key]=counts.get(key,0)+1
    return {"mode":"classical_statevector_simulation","circuit":circuit,"qubits":n,"shots":shots,"seed":seed,
            "probabilities":{format(i,f"0{n}b"):round(p,12) for i,p in enumerate(probs)},"counts":counts,
            "physical_quantum_hardware":False}

def neuromorphic(steps,drive):
    if type(steps) is not int or not 10<=steps<=500 or type(drive) is not int or not 0<=drive<=100:
        raise ValueError("Invalid neuron demo parameters.")
    voltage=0.0;spikes=[]
    for i in range(steps):
        voltage=.85*voltage+drive/100
        if voltage>=1:
            spikes.append(i);voltage=0.0
    return {"mode":"classical_discrete_leaky_integrate_and_fire","steps":steps,"drive":drive,
            "decay":.85,"threshold":1.0,"spike_count":len(spikes),"spike_steps":spikes,
            "physical_neuromorphic_hardware":False}
