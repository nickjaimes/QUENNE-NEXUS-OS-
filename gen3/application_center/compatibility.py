"""Read-only public GitHub compatibility evidence, pinned to a commit."""
import argparse
import json
import re
from urllib.parse import quote, urlsplit
from urllib.request import Request, urlopen
from sync import valid_name, OWNER

SHA = re.compile(r"^[0-9a-f]{40}$")
RULES = (
 ("Python",("pyproject.toml","requirements.txt","setup.py","setup.cfg","Pipfile","poetry.lock")),
 ("Node.js",("package.json","package-lock.json","pnpm-lock.yaml","yarn.lock")),
 ("Rust",("Cargo.toml","Cargo.lock")),
 ("Go",("go.mod","go.sum")),
 ("JVM",("pom.xml","build.gradle","build.gradle.kts")),
 ("Container",("Dockerfile","compose.yaml","docker-compose.yml")),
 ("Static web",("index.html",)),
 ("Debian packaging",("debian",)),
 ("Native build",("CMakeLists.txt","Makefile","meson.build")),
)

def assess_tree(entries):
    if not isinstance(entries,list) or len(entries)>100000:
        raise ValueError("Invalid repository tree")
    names={x["path"] for x in entries if isinstance(x,dict) and isinstance(x.get("path"),str) and ((x.get("type")=="blob" and x.get("mode")!="120000" and x["path"]!="debian") or (x.get("type")=="tree" and x["path"]=="debian"))}
    evidence=[{"runtime":runtime,"files":[f for f in files if f in names]} for runtime,files in RULES if any(f in names for f in files)]
    return {"evidence":evidence,"license":[f for f in ("LICENSE","LICENSE.md","LICENSE.txt","COPYING") if f in names],"classification":"Runtime evidence detected" if evidence else "No recognized root runtime markers","linuxCompatibility":"Not tested","installation":"Blocked pending review","scope":"Root tree only; manifests are evidence, not validated dependencies."}

def get_json(url):
    req=Request(url,headers={"Accept":"application/vnd.github+json","User-Agent":"QUENNE-NEXUS-Compatibility/3"})
    with urlopen(req,timeout=12) as response:
        result=urlsplit(response.geturl())
        if result.scheme!="https" or result.netloc!="api.github.com":
            raise ValueError("Unexpected API response")
        data=response.read(4_000_001)
        if len(data)>4_000_000:
            raise ValueError("API response too large")
        return json.loads(data)

def assess_repo(name, fetch=get_json):
    if not valid_name(name):
        raise ValueError("Invalid repository name")
    base=f"https://api.github.com/repos/{OWNER}/{quote(name,safe='')}"
    repo=fetch(base)
    if not isinstance(repo,dict) or repo.get("private") is not False or repo.get("visibility","public")!="public" or str(repo.get("name","")).lower()!=name.lower() or not isinstance(repo.get("owner"),dict) or str(repo["owner"].get("login","")).lower()!=OWNER or not isinstance(repo.get("default_branch"),str) or not 0<len(repo["default_branch"])<=250:
        raise ValueError("Not a validated public repository")
    commit=fetch(base+"/commits/"+quote(repo["default_branch"],safe=""))
    sha=commit.get("sha","")
    tree_sha=commit.get("commit",{}).get("tree",{}).get("sha","")
    if not isinstance(sha,str) or not SHA.fullmatch(sha) or not isinstance(tree_sha,str) or not SHA.fullmatch(tree_sha):
        raise ValueError("Invalid commit evidence")
    tree=fetch(base+"/git/trees/"+tree_sha)
    if tree.get("sha")!=tree_sha or tree.get("truncated") is not False:
        raise ValueError("Incomplete or mismatched repository tree")
    return {"name":repo["name"],"commit":sha,"tree":tree_sha,"archived":repo.get("archived") is True,**assess_tree(tree.get("tree"))}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("repository")
    args=p.parse_args()
    try:
        print(json.dumps(assess_repo(args.repository),indent=2))
    except (ValueError,OSError,TypeError,KeyError,AttributeError) as err:
        p.exit(2,"Assessment unavailable; installation not approved: "+str(err)+"\n")
if __name__=="__main__":main()
