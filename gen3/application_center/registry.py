"""Reconcile a locally supplied official register against public GitHub IDs."""
import argparse
import json
from pathlib import Path
from sync import validate_rows

SCHEMA = "quenne-official-register-v1"
KINDS = ("Unknown", "Web", "Linux", "Python", "Node.js", "Container", "Research", "Other")
LIMIT = 2_000_000

def load_json(path):
    with Path(path).open("rb") as f:
        data = f.read(LIMIT+1)
    if len(data) > LIMIT:
        raise ValueError("File exceeds 2 MB")
    return json.loads(data)

def validate_register(value):
    if not isinstance(value, dict) or value.get("schema") != SCHEMA:
        raise ValueError("Expected quenne-official-register-v1")
    rows = value.get("records")
    if not isinstance(rows,list) or len(rows)>10000:
        raise ValueError("Invalid official records")
    seen=set()
    result=[]
    for r in rows:
        if not isinstance(r,dict):
            raise ValueError("Invalid official record")
        n,t,k,repo=r.get("number"),r.get("title"),r.get("kind","Unknown"),r.get("repositoryId")
        if type(n) is not int or not 1<=n<=999999 or n in seen or not isinstance(t,str) or not 1<=len(t.strip())<=200 or any(ord(c)<32 or ord(c)==127 for c in t) or k not in KINDS:
            raise ValueError("Invalid or duplicate official number, title, or kind")
        if repo is not None and (not isinstance(repo,str) or not 1<=len(repo)<=24 or not repo.isascii() or not repo.isdecimal() or repo.startswith("0")):
            raise ValueError("Repository ID must be a positive decimal string or null")
        seen.add(n)
        result.append({"number":n,"title":t.strip(),"kind":k,"repositoryId":repo})
    return {"schema":SCHEMA,"records":sorted(result,key=lambda r:r["number"])}

def reconcile(register,catalog):
    records=validate_register(register)["records"]
    if not isinstance(catalog,dict) or catalog.get("owner")!="nickjaimes":
        raise ValueError("Unexpected catalog owner")
    repos=catalog.get("repositories")
    validate_rows(repos)
    by_id={r["id"]:r for r in repos}
    rows=[]
    for r in records:
        repo=by_id.get(r["repositoryId"])
        status="Mapped public repository" if repo else "Not in public catalog" if r["repositoryId"] else "Unmapped"
        rows.append({**r,"mapping":status,"repository":repo["name"] if repo else None,"sourceStatus":repo["status"] if repo else None})
    mapped_ids={r["repositoryId"] for r in rows if r["mapping"]=="Mapped public repository"}
    return {"schema":"quenne-reconciliation-v1","evidence":"User-supplied register; numbering and classifications are not independently authenticated","officialRecords":len(rows),"mappedRecords":sum(r["mapping"]=="Mapped public repository" for r in rows),"unmappedRecords":sum(r["mapping"]=="Unmapped" for r in rows),"notInPublicCatalog":sum(r["mapping"]=="Not in public catalog" for r in rows),"publicRepositories":len(repos),"unlinkedPublicRepositories":len(repos)-len(mapped_ids),"nativeVerified":0,"records":rows}

def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("register",type=Path)
    p.add_argument("--catalog",type=Path,default=Path(__file__).with_name("catalog.json"))
    a=p.parse_args(argv)
    try:
        print(json.dumps(reconcile(load_json(a.register),load_json(a.catalog)),indent=2))
    except (ValueError,OSError,TypeError,KeyError,AttributeError) as e:
        p.exit(2,"Registry rejected: "+str(e)+"\n")
if __name__=="__main__":
    main()
