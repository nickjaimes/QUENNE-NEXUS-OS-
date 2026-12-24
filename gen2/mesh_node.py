#!/usr/bin/env python3
"""Opt-in trusted Linux node: fixed CPU trial only, mutually authenticated TLS."""
import argparse
from mesh import NodeServer, tls_context, MeshError
from engine import OllamaAdapter
from planner import load_profiles, PlanningError

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--id",required=True);p.add_argument("--bind",default="127.0.0.1")
    p.add_argument("--port",type=int,default=8777)
    p.add_argument("--ca",required=True);p.add_argument("--cert",required=True);p.add_argument("--key",required=True)
    p.add_argument("--coordinator-fingerprint",required=True)
    p.add_argument("--allow-model",action="append",default=[])
    p.add_argument("--model-profiles",help="Explicit local profile file; no remote inference without profiles.")
    a=p.parse_args()
    if not 1024<=a.port<=65535:p.error("Choose unprivileged port.")
    try:
        ctx=tls_context(a.ca,a.cert,a.key,server=True)
        profiles=load_profiles(a.model_profiles,set(a.allow_model))
        with NodeServer(a.bind,a.port,a.id,ctx,a.coordinator_fingerprint,adapter=OllamaAdapter(a.allow_model),profiles=profiles) as node:
            print(f"NEXUS node {a.id} listening at {node.server_address}; inference disabled unless explicitly profiled.",flush=True)
            try:node.serve_forever()
            except KeyboardInterrupt:pass
    except (OSError,ValueError,MeshError,PlanningError) as e:p.error("Node setup rejected; check private address and TLS configuration.")
if __name__=="__main__": main()
