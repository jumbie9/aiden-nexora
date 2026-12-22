import hashlib, json, subprocess, tempfile, uuid, threading, os
from pathlib import Path
from .config import DATA
from . import tuning, engine, store
LOCK=threading.RLock()
PROPOSAL=DATA/"proposal.json"
BACK=DATA/"ranking.previous.py"
def atomic(path, contents):
    tmp=path.with_suffix(path.suffix+".tmp")
    tmp.write_text(contents,encoding="utf-8"); os.replace(tmp,path)
def digest(s): return hashlib.sha256(s.encode()).hexdigest()
def get():
    return json.loads(PROPOSAL.read_text()) if PROPOSAL.exists() else {}
def propose(goal):
    src=engine.infer([{"role":"system","content":"Return only plain Python source, no markdown. Write one function rank_score(matches, length) with one return expression. Allowed: + - * /, numeric constants, matches and length only. Score must increase monotonically with matches for lengths 0-10000. No calls, imports, loops, or other syntax."},{"role":"user","content":goal+"\nCurrent source:\n"+tuning.source()}]).strip()
    if src.startswith("```"): src="\n".join(src.splitlines()[1:-1])
    return submit(src)
def submit(src):
    tuning.validate(src)
    with LOCK:
        p={"source":src,"sha256":digest(src),"base":digest(tuning.source()),"status":"pending","detail":"Review candidate and run isolated tests."}
        atomic(PROPOSAL,json.dumps(p)); store.log("proposal",p["sha256"][:12])
        return p
def test():
    with LOCK:
        p=get()
        if not p: raise ValueError("No proposal")
        tuning.validate(p["source"])
        p.update(sandbox(p["source"]))
        atomic(PROPOSAL,json.dumps(p)); store.log("sandbox",p["status"])
        return p
def apply(expected):
    with LOCK:
        p=get()
        if p.get("status")!="passed" or p.get("sha256")!=expected or digest(p["source"])!=expected or p["base"]!=digest(tuning.source()): raise ValueError("Proposal not tested, changed, or stale")
        tuning.validate(p["source"])
        atomic(BACK,tuning.source()); atomic(tuning.ACTIVE,p["source"])
        p["status"]="applied"; atomic(PROPOSAL,json.dumps(p)); store.log("ranking update",expected[:12])
        return p
def rollback():
    with LOCK:
        if not BACK.exists(): raise ValueError("No previous revision")
        src=BACK.read_text(); tuning.validate(src); atomic(tuning.ACTIVE,src)
        p=get(); p["status"]="rolled back"; atomic(PROPOSAL,json.dumps(p)); store.log("rollback","ranking restored")
        return p

def sandbox(src):
    tuning.validate(src)
    out={}
    name="nexora-test-"+uuid.uuid4().hex[:10]
    runner='''import math
from candidate import rank_score
for length in (0,1,50,100,1000,5000,10000):
    last=-math.inf
    for matches in range(101):
        v=rank_score(matches,length)
        assert math.isfinite(v) and abs(v)<1e8 and v>=last
        last=v
print("Sandbox ranking checks passed")
'''
    with tempfile.TemporaryDirectory() as d:
        Path(d,"candidate.py").write_text(src); Path(d,"check.py").write_text(runner)
        cmd=["docker","run","--name",name,"--rm","--pull=never","--network=none","--read-only","--cap-drop=ALL","--security-opt=no-new-privileges","--memory=128m","--cpus=0.5","--pids-limit=32","--user=65534:65534","-e","PYTHONDONTWRITEBYTECODE=1","-v",str(Path(d).resolve())+":/work:ro","-w","/work","python:3.12-slim","python","check.py"]
        if os.name!="nt": os.chmod(d,0o755)
        try:
            r=subprocess.run(cmd,capture_output=True,text=True,timeout=45)
            out["status"]="passed" if r.returncode==0 else "failed"
            out["detail"]=(r.stdout+r.stderr)[-2000:]
        except (OSError,subprocess.TimeoutExpired) as e:
            out["status"]="failed"; out["detail"]="Docker sandbox unavailable or timed out: "+type(e).__name__
            try: subprocess.run(["docker","rm","-f",name],capture_output=True,timeout=10)
            except (OSError,subprocess.TimeoutExpired): pass
    return out
