"""Public GitHub discovery; all-or-nothing snapshots and local cache."""
import json
import os
import re
import tempfile
import time
from pathlib import Path
from urllib.request import Request, urlopen
from urllib.error import HTTPError
from urllib.parse import urlsplit

OWNER = "nickjaimes"
TTL = 3600
MAX_PAGES = 100
NAME = re.compile(r"^[A-Za-z0-9_.-]{1,100}$")
ID = re.compile(r"^[0-9]+$")
STATUSES = {"Archived", "Empty", "Source available"}

def valid_name(value):
    return isinstance(value, str) and bool(NAME.fullmatch(value)) and value not in (".", "..")

def validate_rows(rows):
    if not isinstance(rows, list) or len(rows) > MAX_PAGES * 100:
        raise ValueError("Invalid catalog")
    ids, names = set(), set()
    for r in rows:
        if not isinstance(r, dict) or not isinstance(r.get("id"), str) or not ID.fullmatch(r["id"]) or not valid_name(r.get("name")) or r.get("status") not in STATUSES:
            raise ValueError("Invalid repository")
        name = r["name"].lower()
        if r["id"] in ids or name in names:
            raise ValueError("Duplicate repository; retry synchronization")
        ids.add(r["id"])
        names.add(name)
    return rows

def difference(old_rows, new_rows):
    old, fresh = ({r["id"]: r for r in x} for x in (old_rows, new_rows))
    return {"added": [r["name"] for r in new_rows if r["id"] not in old],
            "removed": [r["name"] for r in old_rows if r["id"] not in fresh],
            "renamed": [{"from": old[r["id"]]["name"], "to": r["name"]} for r in new_rows if r["id"] in old and r["name"] != old[r["id"]]["name"]]}

def get_page(page):
    url = f"https://api.github.com/users/{OWNER}/repos?type=owner&sort=full_name&direction=asc&per_page=100&page={page}"
    request = Request(url, headers={"Accept": "application/vnd.github+json", "User-Agent": "QUENNE-NEXUS-Application-Center/2"})
    try:
        with urlopen(request, timeout=12) as response:
            parsed = urlsplit(response.geturl())
            if parsed.scheme != "https" or parsed.netloc != "api.github.com":
                raise ValueError("Unexpected GitHub response URL")
            data = response.read(4_000_001)
            if len(data) > 4_000_000:
                raise ValueError("GitHub response too large")
            return json.loads(data)
    except HTTPError as err:
        if err.code in (403, 429):
            raise ValueError("GitHub rate limit or access restriction. Try again later.") from err
        raise

def discover(fetch_page=get_page):
    rows = []
    deadline = time.monotonic() + 60
    for page in range(1, MAX_PAGES + 1):
        if time.monotonic() > deadline:
            raise TimeoutError("Synchronization timed out")
        data = fetch_page(page)
        if not isinstance(data, list) or len(data) > 100:
            raise ValueError("Invalid GitHub page")
        for r in data:
            if not isinstance(r, dict) or not isinstance(r.get("owner"), dict) or str(r["owner"].get("login","")).lower() != OWNER or r.get("private") is not False or r.get("visibility","public") != "public" or not valid_name(r.get("name")) or type(r.get("id")) is not int or r["id"] <= 0 or type(r.get("archived")) is not bool or type(r.get("size")) is not int or r["size"] < 0:
                raise ValueError("Unexpected repository record; catalog unchanged")
            rows.append({"id": str(r["id"]), "name": r["name"], "status": "Archived" if r["archived"] else "Empty" if r["size"] == 0 else "Source available"})
        if len(data) < 100:
            return sorted(validate_rows(rows), key=lambda r: r["name"].casefold())
    raise ValueError("Discovery page safety limit reached; catalog unchanged")

def cache_path():
    return Path(os.environ.get("XDG_CACHE_HOME") or Path.home()/".cache") / "quenne-nexus" / "catalog-v2.json"

def read_cache(path=None):
    path = Path(path or cache_path())
    try:
        with path.open(encoding="utf-8") as f:
            data = json.load(f)
        validate_rows(data["rows"])
        t = data["syncedAt"]
        if type(t) not in (int,float) or not 0 < t <= time.time()+60:
            return None
        changes = data["changes"]
        if not all(isinstance(changes[k],list) and all(valid_name(x) for x in changes[k]) for k in ("added","removed")) or not isinstance(changes["renamed"],list) or not all(isinstance(r,dict) and valid_name(r.get("from")) and valid_name(r.get("to")) for r in changes["renamed"]):
            return None
        return data
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        return None

def write_cache(data, path=None):
    path = Path(path or cache_path())
    path.parent.mkdir(parents=True,exist_ok=True)
    temp = None
    try:
        with tempfile.NamedTemporaryFile(mode="w",encoding="utf-8",dir=path.parent,delete=False) as f:
            temp=Path(f.name)
            json.dump(data,f,ensure_ascii=False)
        os.replace(temp,path)
    finally:
        if temp is not None and temp.exists():
            temp.unlink()
