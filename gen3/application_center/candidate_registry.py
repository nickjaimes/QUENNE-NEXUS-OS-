"""Create an unnumbered public-repository candidate report; no installs or executions."""
import argparse
import json
import re
from pathlib import Path
from registry import load_json, validate_register, SCHEMA
from sync import validate_rows

REVIEW_SCHEMA="quenne-candidate-review-v1"
DECISIONS=("Unreviewed","Application candidate","Research/support","Needs review","Excluded")
ID=re.compile(r"[1-9][0-9]{0,23}")

def validate_reviews(value):
    if not isinstance(value,dict) or value.get("schema")!=REVIEW_SCHEMA or not isinstance(value.get("records"),list) or len(value["records"])>10000:
        raise ValueError("Invalid candidate-review records")
    decisions={}
    for r in value["records"]:
        if not isinstance(r,dict) or not isinstance(r.get("repositoryId"),str) or not ID.fullmatch(r["repositoryId"]) or r["repositoryId"] in decisions or r.get("decision") not in DECISIONS[1:]:
            raise ValueError("Invalid or duplicate candidate decision")
        decisions[r["repositoryId"]]=r["decision"]
    return decisions

def candidate_report(catalog,official=None,reviews=None):
    if not isinstance(catalog,dict) or catalog.get("owner")!="nickjaimes":
        raise ValueError("Unexpected catalog owner")
    repos=validate_rows(catalog.get("repositories"))
    official=validate_register(official if official is not None else {"schema":SCHEMA,"records":[]})
    decisions=validate_reviews(reviews if reviews is not None else {"schema":REVIEW_SCHEMA,"records":[]})
    mapped={}
    for r in official["records"]:
        if r["repositoryId"] is not None:
            mapped.setdefault(r["repositoryId"],[]).append(r["number"])
    records=[{"repositoryId":r["id"],"name":r["name"],"sourceStatus":r["status"],"decision":decisions.get(r["id"],"Unreviewed"),"officialNumbers":mapped.get(r["id"],[]),"nativeVerified":False} for r in repos]
    return {"schema":"quenne-provisional-candidates-v1","scope":"Public repository projects, manual triage only; no native certification","publicRepositories":len(records),"sourceAvailable":sum(r["sourceStatus"]=="Source available" for r in records),"reviewed":sum(r["decision"]!="Unreviewed" for r in records),"applicationCandidates":sum(r["decision"]=="Application candidate" for r in records),"officialMappedRepositories":sum(bool(r["officialNumbers"]) for r in records),"nativeVerified":0,"records":records}

def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--catalog",type=Path,default=Path(__file__).with_name("catalog.json"))
    p.add_argument("--official",type=Path)
    p.add_argument("--reviews",type=Path)
    a=p.parse_args(argv)
    try:
        report=candidate_report(load_json(a.catalog),load_json(a.official) if a.official else None,load_json(a.reviews) if a.reviews else None)
        print(json.dumps(report,indent=2))
    except (ValueError,OSError,TypeError,KeyError,AttributeError) as e:
        p.exit(2,"Candidate registry rejected: "+str(e)+"\n")
if __name__=="__main__":
    main()
