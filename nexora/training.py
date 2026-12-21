"""Opt-in local CUDA adapter training with fixed data, isolated process, fail-closed promotion."""
import os,re,json,time,uuid,hashlib,threading,subprocess,sys,shutil,tempfile
from pathlib import Path
from . import config,store,native,languages
LOCK=threading.Lock()
def root():return config.DATA/"language_adapters"
def permitted():
    return (not config.CLOUD and config.PROVIDER=="native" and config.MODEL in native.MODELS
      and os.getenv("HOST","127.0.0.1") in ("127.0.0.1","::1","localhost")
      and os.getenv("NEXORA_NATIVE_BACKEND","transformers")=="transformers"
      and os.getenv("NEXORA_LOCAL_TRAINING","0")=="1")
def enabled():return permitted() and not store.setting("training_paused",False) and not store.setting("paused",False)
def fingerprint():
    # Bind adapter to the verified installer model manifest, not just a model alias.
    p=native.model_path()/".integrity.json"
    if not p.is_file() or p.is_symlink():return ""
    return hashlib.sha256(p.read_bytes()).hexdigest()
def active_id():
    if config.CLOUD or config.PROVIDER!="native" or os.getenv("NEXORA_NATIVE_BACKEND","transformers")!="transformers":return ""
    record=store.setting("language_adapter_active",{})
    if not isinstance(record,dict):return ""
    ident=record.get("id","")
    if not isinstance(ident,str) or not re.fullmatch("[a-f0-9]{32}",ident) or record.get("model")!=config.MODEL:return ""
    try:
        if not fingerprint() or record.get("base")!=fingerprint():return ""
        p=root()/ident
        if p.is_symlink() or root().is_symlink():return ""
        for name in ("adapter_model.safetensors","adapter_config.json"):
            f=p/name
            if not f.is_file() or f.is_symlink() or hashlib.sha256(f.read_bytes()).hexdigest()!=record.get(name):return ""
    except OSError:return ""
    return ident
def active_adapter():
    ident=active_id()
    return str(root()/ident) if ident else None
def corpus_hash():
    h=hashlib.sha256()
    for f in ("practice.json","assessment.json","starter.json"):h.update((languages.DATA/f).read_bytes())
    return h.hexdigest()
def status():
    return {"available":permitted(),"enabled":enabled(),"running":LOCK.locked(),"active":active_id(),"last":store.setting("training_last",{}),"dataset_examples":len(json.loads((languages.DATA/"practice.json").read_text(encoding="utf8"))),"mode":"local CUDA LoRA; curated examples only"}
def result(state,detail,**extra):
    d={"status":state,"detail":detail,"at":store.now(),**extra};store.set_setting("training_last",d);store.log("adapter training",state+" · "+detail);return d
def score_gate(before,after,n):
    return (isinstance(before,list) and isinstance(after,list) and len(before)==len(after)==n and n>=20
        and all(type(x) is bool for x in before+after)
        and all(not b or a for b,a in zip(before,after)) and sum(after)>sum(before))
def rollback():
    if config.CLOUD:raise ValueError("Model adapters are local only")
    with store.connect() as c:
        c.executemany("INSERT OR REPLACE INTO settings VALUES (?,?)",[("training_paused","true"),("language_adapter_active","{}")])
    return result("rolled back","Base model selected; training paused. Adapter files retained.")
def process(candidate,stop):
    # Minimal child environment: no API keys, no public web content, no arbitrary command inputs.
    allowed=("PATH","SYSTEMROOT","WINDIR","TEMP","TMP","HOME","USERPROFILE","LOCALAPPDATA","APPDATA","LD_LIBRARY_PATH","CUDA_VISIBLE_DEVICES")
    env={k:v for k,v in os.environ.items() if k in allowed}
    env.update(HF_HUB_OFFLINE="1",TRANSFORMERS_OFFLINE="1",TOKENIZERS_PARALLELISM="false",PYTHONUTF8="1")
    args=[sys.executable,str(config.ROOT/"tools/train_language_adapter.py"),str(native.model_path()),str(candidate)]
    with tempfile.TemporaryFile() as output:
        with tempfile.TemporaryFile() as errors:
            proc=subprocess.Popen(args,env=env,stdout=output,stderr=errors,cwd=config.ROOT)
            deadline=time.monotonic()+1800
            try:
                while proc.poll() is None:
                    if stop.wait(1) or not enabled() or time.monotonic()>deadline:
                        proc.terminate()
                        try:proc.wait(5)
                        except subprocess.TimeoutExpired:proc.kill();proc.wait()
                        raise RuntimeError("Training interrupted or timed out.")
                if proc.returncode:raise RuntimeError("Training worker failed; check local CUDA, VRAM, model files and PEFT dependencies.")
                output.seek(0)
                return json.loads(output.read(65536))
            finally:
                if proc.poll() is None:proc.kill();proc.wait()
def cycle(stop=None):
    stop=stop or threading.Event()
    if not enabled():return {"status":"disabled"}
    if not LOCK.acquire(False):return {"status":"busy"}
    candidate=None;gpu=False
    try:
        if active_id():return {"status":"adapter active"}
        if not native.status()["ready"] or not fingerprint():return result("not ready","Install and verify the native model first.")
        from portable_ops import model_files
        if not model_files(native.model_path(),deep=True)[0]:return result("not ready","Base model integrity check failed.")
        base=fingerprint();signature=config.MODEL+":"+base+":"+corpus_hash()
        prior=store.setting("training_attempt",{})
        if prior.get("signature")==signature and time.time()-prior.get("at",0)<86400*7:return {"status":"waiting"}
        from . import engine
        gpu=engine.GPU_LOCK.acquire(False)
        if not gpu:return {"status":"GPU busy"}
        if not enabled() or stop.is_set():return {"status":"disabled"}
        if root().is_symlink():return result("rejected","Adapter directory cannot be a symbolic link.")
        root().mkdir(parents=True,exist_ok=True)
        if shutil.disk_usage(root()).free<5*1024**3:return result("not ready","At least 5 GiB free space is required.")
        # Cap generated candidates; never delete a previous accepted adapter automatically.
        if sum(1 for p in root().iterdir() if p.is_dir())>=8:return result("not ready","Adapter directory limit reached; review old adapters.")
        ident=uuid.uuid4().hex;candidate=root()/ident
        candidate.mkdir()
        store.set_setting("training_attempt",{"signature":signature,"at":time.time()})
        report=process(candidate,stop)
        n=44 # 20 starter + 24 held-out/guard tests
        before=report.get("before");after=report.get("after")
        if not score_gate(before,after,n):return result("rejected","Candidate did not improve fixed tests without regressing any previously passing item.")
        if not enabled() or stop.is_set() or fingerprint()!=base:return result("rejected","Training permission or base model changed before promotion.")
        manifest={"id":ident,"model":config.MODEL,"base":base,"corpus":corpus_hash()}
        for name in ("adapter_model.safetensors","adapter_config.json"):
            f=candidate/name
            if not f.is_file() or f.is_symlink() or not 0<f.stat().st_size<128*1024**2:return result("rejected","Candidate adapter files missing or invalid.")
            manifest[name]=hashlib.sha256(f.read_bytes()).hexdigest()
        # Serialize rollback and publish using a DB write transaction. Recheck pause inside it.
        with store.connect() as c:
            c.execute("BEGIN IMMEDIATE")
            paused=any(json.loads(r[0]) for r in c.execute("SELECT value FROM settings WHERE key IN ('paused','training_paused')"))
            if not paused:c.execute("INSERT OR REPLACE INTO settings VALUES (?,?)",("language_adapter_active",json.dumps(manifest)))
        if paused:return result("rejected","Training paused before promotion.")
        candidate=None
        return result("promoted","Adapter improved the fixed held-out samples with no per-item regressions. This is not full proficiency.",baseline=sum(before),candidate=sum(after),total=n)
    except Exception:
        return result("failed","Local training failed or was interrupted; existing base model unchanged.")
    finally:
        if candidate is not None:shutil.rmtree(candidate,ignore_errors=True)
        if gpu:
            from . import engine
            engine.GPU_LOCK.release()
        LOCK.release()
def worker(stop):
    # Delay after startup and schedule at most one check each hour.
    while not stop.wait(60):
        try:
            if enabled():cycle(stop)
        except Exception:store.log("adapter training","worker error")
        if stop.wait(3540):return
