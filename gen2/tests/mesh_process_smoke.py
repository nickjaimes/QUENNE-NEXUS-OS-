"""Optional: two actual node processes + coordinator, local-only ephemeral TLS.
Requires Linux and OpenSSL. No external traffic or existing credentials.
"""
import http.client
import json
from pathlib import Path
import select
import socket
import subprocess
import sys
import tempfile
import time
from test_mesh import certificates

ROOT=Path(__file__).resolve().parents[1]
def port():
    with socket.socket() as s:s.bind(("127.0.0.1",0));return s.getsockname()[1]
def start(script,args,processes):
    p=subprocess.Popen([sys.executable,str(ROOT/script),*map(str,args)],stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)
    processes.append(p)
    if not select.select([p.stdout],[],[],6)[0]:raise RuntimeError("Process startup timed out.")
    line=p.stdout.readline()
    if not line:raise RuntimeError("Process startup failed: "+p.stderr.read())
    return p,line
def api(port,token,path,body=None):
    h={"Authorization":"Bearer "+token,"Origin":f"http://127.0.0.1:{port}"}
    if body is not None:h["Content-Type"]="application/json"
    c=http.client.HTTPConnection("127.0.0.1",port,timeout=10)
    try:
        c.request("POST" if body is not None else "GET",path,None if body is None else json.dumps(body),h)
        r=c.getresponse();data=json.loads(r.read())
        if r.status>=300:raise RuntimeError(f"API {r.status}: {data}")
        return data
    finally:c.close()
def main():
    with tempfile.TemporaryDirectory() as temp:
        root=Path(temp);pins=certificates(root);processes=[]
        try:
            nodes=[]
            for ident in ("node-a","node-b"):
                p=port()
                start("mesh_node.py",["--id",ident,"--port",p,"--ca",root/"ca.crt","--cert",root/(ident+".crt"),
                      "--key",root/(ident+".key"),"--coordinator-fingerprint",pins["coordinator"]],processes)
                nodes.append({"id":ident,"host":"127.0.0.1","port":p,"fingerprint":pins[ident]})
            cfg={"ca":"ca.crt","cert":"coordinator.crt","key":"coordinator.key","nodes":nodes}
            config=root/"mesh.json";config.write_text(json.dumps(cfg))
            p=port()
            coord,_=start("server.py",["--port",p,"--volatile","--mesh-config",config],processes)
            token=coord.stdout.readline().split(": ",1)[1].strip()
            assert api(p,token,"/api/v2/status")["version"]=="0.2.0-beta.2"
            for _ in range(2):
                found=api(p,token,"/api/v2/mesh/discover",{})["nodes"]
                assert len(found)==2 and all(x["online"] for x in found),found
                time.sleep(.3)
            proposal=api(p,token,"/api/v2/plan",{"kind":"mesh_cpu","request":{"milliseconds":100}})
            j=proposal["job"]
            api(p,token,f"/api/v2/jobs/{j['id']}/approve",{"digest":j["digest"]})
            deadline=time.monotonic()+12
            while time.monotonic()<deadline:
                result=api(p,token,f"/api/v2/jobs/{j['id']}")
                if result["state"] in ("COMPLETED","FAILED","CANCELLED"):break
                time.sleep(.05)
            assert result["state"]=="COMPLETED",result
            assert result["result"]["node"] in ("node-a","node-b")
            print("Two independent TLS node processes discovered; approved real CPU trial completed on",result["result"]["node"])
        finally:
            for proc in reversed(processes):
                if proc.poll() is None:proc.terminate()
                try:proc.wait(timeout=3)
                except subprocess.TimeoutExpired:proc.kill();proc.wait()
if __name__=="__main__":main()
