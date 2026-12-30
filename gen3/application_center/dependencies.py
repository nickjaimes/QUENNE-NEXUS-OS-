"""Inspect recognized, pinned dependency manifests. No resolver or installer."""
import argparse
import base64
import json
import re
from urllib.parse import quote
from compatibility import assess_repo, get_json, SHA
from sync import valid_name, OWNER

MAX_BYTES=262144
FILES=("requirements.txt","package.json")
PY_REQ=re.compile(r"^([A-Za-z0-9][A-Za-z0-9._-]{0,99})\s*((?:(?:==|!=|~=|>=|<=|>|<)\s*[0-9][A-Za-z0-9.*+_-]*(?:\s*,\s*(?:==|!=|~=|>=|<=|>|<)\s*[0-9][A-Za-z0-9.*+_-]*)*)?)\s*(?:\s+#.*)?$")
NODE_NAME=re.compile(r"^(?:@[a-z0-9._-]+/)?[a-z0-9][a-z0-9._-]{0,99}$",re.I)
NODE_SPEC=re.compile(r"^[~^<>=*v0-9][0-9A-Za-z.*^~<>=| +.-]*$")
def pin(spec,ecosystem):
    m=re.fullmatch(r"==([0-9][0-9A-Za-z.+_-]*)" if ecosystem=="Python" else r"([0-9]+\.[0-9]+\.[0-9]+(?:-[0-9A-Za-z.-]+)?)",spec)
    return m.group(1) if m else None

def parse_requirements(text):
    if not isinstance(text,str) or len(text)>MAX_BYTES:raise ValueError("Manifest too large")
    rows=[];manual=0
    for line in text.splitlines():
        line=line.strip()
        if not line or line.startswith("#"):continue
        m=PY_REQ.fullmatch(line)
        if not m:manual+=1;continue
        name=re.sub(r"[-_.]+","-",m.group(1).lower())
        spec=re.sub(r"\s+","",m.group(2))
        rows.append({"ecosystem":"Python","name":name,"scope":"runtime","spec":spec or "Unpinned","exact":pin(spec,"Python")})
    return rows,manual

def parse_package(text):
    if not isinstance(text,str) or len(text)>MAX_BYTES:raise ValueError("Manifest too large")
    obj=json.loads(text)
    if not isinstance(obj,dict):raise ValueError("Invalid package.json")
    rows=[];manual=0
    for key,scope in (("dependencies","runtime"),("devDependencies","development"),("optionalDependencies","optional"),("peerDependencies","peer")):
        group=obj.get(key,{})
        if not isinstance(group,dict):raise ValueError("Invalid dependency section")
        for name,spec in group.items():
            if not NODE_NAME.fullmatch(name) or not isinstance(spec,str) or len(spec)>100 or not NODE_SPEC.fullmatch(spec):
                manual+=1;continue
            rows.append({"ecosystem":"Node.js","name":name.lower(),"scope":scope,"spec":spec,"exact":pin(spec,"Node.js")})
    return rows,manual

def conflicts(rows):
    groups={}
    for r in rows:
        if r["exact"]:groups.setdefault(r["ecosystem"]+":"+r["name"],set()).add(r["exact"])
    return [{"name":k,"versions":sorted(v)} for k,v in groups.items() if len(v)>1]

def inspect(assessment,fetch=get_json):
    name,commit=assessment["name"],assessment["commit"]
    if not valid_name(name) or not SHA.fullmatch(commit):raise ValueError("Pinned assessment required")
    found={f for r in assessment["evidence"] for f in r["files"]}
    files=[f for f in FILES if f in found];rows=[];manual=0
    for f in files:
        item=fetch(f"https://api.github.com/repos/{OWNER}/{quote(name,safe='')}/contents/{f}?ref={commit}")
        if item.get("type")!="file" or item.get("path")!=f or item.get("encoding")!="base64" or type(item.get("size")) is not int or not 0<=item["size"]<=MAX_BYTES or not isinstance(item.get("content"),str) or len(item["content"])>MAX_BYTES*2:
            raise ValueError("Unsupported manifest response")
        raw=base64.b64decode(re.sub(r"\s","",item["content"]),validate=True)
        if len(raw)!=item["size"]:raise ValueError("Manifest size mismatch")
        parsed,unsupported=(parse_requirements if f=="requirements.txt" else parse_package)(raw.decode("utf-8"))
        rows.extend(parsed);manual+=unsupported
    return {"name":name,"commit":commit,"files":files,"dependencies":rows,"manualReviewEntries":manual,"conflicts":conflicts(rows),"status":"Analysis only; dependency resolution, vulnerability review and installation remain unapproved."}

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("repository");args=p.parse_args()
    try:print(json.dumps(inspect(assess_repo(args.repository)),indent=2))
    except (ValueError,OSError,TypeError,KeyError,AttributeError) as err:p.exit(2,"Dependency analysis unavailable: "+str(err)+"\n")
if __name__=="__main__":main()
