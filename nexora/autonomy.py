"""Opt-in autonomous evolution of a single interpreted arithmetic ranking module.
No model/tool commands, arbitrary file paths, network input, or changes to safeguards.
"""
import os, time, threading, ipaddress, math, hashlib
from . import store,tuning,evolution,config

RUN_LOCK=threading.Lock()
INTERVAL=max(300,int(os.getenv("NEXORA_EVOLUTION_SECONDS","1800")))
# Fixed synthetic preferences: relevance dominates, equal overlap prefers concise evidence.
# These are engineering heuristics, not independent ground-truth facts.
TRAIN=[((3,200),(2,900)),((2,200),(2,900)),((4,1200),(3,150)),((1,100),(1,1200)),((7,1800),(6,250))]
HOLDOUT=[((5,900),(4,100)),((3,160),(3,1400)),((2,1700),(1,100)),((4,300),(4,1750)),((6,1100),(5,200))]
def cloud_available():
    return config.CLOUD and os.getenv("NEXORA_CLOUD_EVOLUTION")=="1"
def available():
    return cloud_available() or not config.CLOUD and os.getenv("NEXORA_AUTONOMY")=="1" and os.getenv("HOST","127.0.0.1") in {"127.0.0.1","::1","localhost"} and config.PROVIDER in {"ollama","native"}
def enabled(): return available() and store.setting("autonomy_enabled",False)
def configure(on):
    if on and not available(): raise ValueError("Enable AETHER_CLOUD_EVOLUTION=1 on cloud, or use a local launcher with native inference or Ollama")
    with evolution.LOCK: store.set_setting("autonomy_enabled",bool(on))
    return status()
def status():
    rows=store.feedback_rows()
    t,h=feedback_pairs(rows)
    lt,lh=library_pairs()
    return {"test_mode":"restricted arithmetic interpreter" if config.CLOUD else "restricted interpreter + Docker","model_proposals":os.getenv("NEXORA_MODEL_EVOLUTION")=="1","library_training_pairs":len(lt),"library_validation_pairs":len(lh),"available":available(),"enabled":enabled(),"running":RUN_LOCK.locked(),"interval_seconds":INTERVAL,
            "feedback":len(rows),"training_pairs":len(t),"validation_pairs":len(h),
            "last":store.setting("autonomy_last",{}),"history":store.setting("autonomy_history",[]),
            "active_hash":evolution.digest(tuning.source()),"deployment":store.setting("autonomy_deployment",{})}
def feedback_pairs(rows):
    groups={}
    for row in rows: groups.setdefault(row["chat_id"],[]).append(row)
    train=[]; hold=[]
    for key,rs in groups.items():
        pos=[(r["matches"],r["length"]) for r in rs if r["useful"]]
        neg=[(r["matches"],r["length"]) for r in rs if not r["useful"]]
        # Stable conversation-level split. Prevent identical pair or same conversation leakage.
        target=hold if int(hashlib.sha256(str(key).encode()).hexdigest(),16)%3==0 else train
        for p in pos:
            for n in neg:
                if p!=n: target.append((p,n))
    return train[:2000],hold[:2000]
def library_pairs():
    """Weak self-supervision from public titles: relevant document vs different document.
    Hold out the query document by stable URL; never claim the signal verifies truth.
    """
    from . import research
    with store.connect() as c:
        rows=[dict(r) for r in c.execute("SELECT * FROM knowledge ORDER BY url LIMIT 180")]
    rows=[r for r in rows if research.evidence([r])]
    train=[];hold=[]
    for i,row in enumerate(rows):
        q=row["title"][:240]
        positive=store.rank_features(q,row)
        if not positive[0]:continue
        target=hold if int(hashlib.sha256(row["url"].encode()).hexdigest(),16)%3==0 else train
        for delta in (1,3,7):
            if len(rows)<=delta:continue
            neg=rows[(i+delta)%len(rows)]
            if store.words(q)&store.words(neg["title"]):continue
            negative=store.rank_features(q,neg)
            if positive!=negative:target.append((positive,negative))
    return train[:400],hold[:400]

def model_candidate(base,before):
    # No user messages, web content, credentials, tools or filesystem access supplied.
    from . import engine
    if os.getenv("NEXORA_MODEL_EVOLUTION")!="1":return None
    try:
        src=engine.infer([{"role":"system","content":"Return one plain Python function rank_score(matches, length) with exactly one return expression. Only numeric constants, matches, length, + - * /, and parentheses. Increase with matches. No imports, calls, other syntax, or prose."},{"role":"user","content":"Improve relevance ranking without regression. Current code:\n"+base+"\nAggregate scores: "+str(before)}]).strip()
        if src.startswith("```"):src="\n".join(src.splitlines()[1:-1])
        tuning.validate(src);return src
    except Exception:return None

def interpreter_test(src):
    try:
        fn=tuning.validate(src)
        for length in (0,1,10,50,100,1000,2500,5000,10000,20000):
            previous=-math.inf
            for matches in range(101):
                v=fn(matches,length)
                if not math.isfinite(v) or abs(v)>=1e8 or v<previous:raise ValueError("Ranking regression or invalid value")
                previous=v
        return {"status":"passed","detail":"Restricted arithmetic interpreter checks passed; no generated Python executed"}
    except (ValueError,ArithmeticError):return {"status":"failed","detail":"Restricted arithmetic interpreter rejected candidate"}

def measure(source,pairs):
    if not pairs: return None
    fn=tuning.validate(source)
    result=0
    for a,b in pairs:
        x,y=fn(*a),fn(*b)
        if not math.isfinite(x) or not math.isfinite(y) or abs(x)>1e8 or abs(y)>1e8: raise ValueError("Non-finite or unbounded candidate output")
        result+=1 if x>y else .5 if x==y else 0
    return result/len(pairs)
def candidates():
    # Real generated Python source, not arbitrary executable model completions.
    # Explore bounded families with positive overlap and length penalties/bonuses.
    for weight in (4,10,18):
        for coeff in (-2,-.5,0,.5,2):
            yield f"def rank_score(matches, length):\n    return matches * {weight} + length / 1000 * {coeff}\n"
        for factor in (.05,.2,.5):
            yield f"def rank_score(matches, length):\n    return matches * {weight} / (1 + length / 1000 * {factor})\n"
def quality(src,t,h):
    return {"synthetic_train":measure(src,TRAIN),"synthetic_holdout":measure(src,HOLDOUT),
            "feedback_train":measure(src,t),"feedback_holdout":measure(src,h)}
def no_regression(a,b):
    return all(b[k]>=a[k]-1e-9 for k in ("synthetic_holdout","feedback_holdout") if a[k] is not None)
def improves(a,b):
    return any(b[k]>a[k]+1e-9 for k in ("synthetic_holdout","feedback_holdout") if a[k] is not None)
def select(base,t,h,extra=None):
    before=quality(base,t,h)
    # Selection depends on training only; held-out data is used once on the selected candidate.
    def objective(src):
        a=measure(src,TRAIN); b=measure(src,t)
        return (a if b is None else (a+b)/2,a)
    opts=[]
    for src in list(candidates())+([extra] if extra else []):
        try:
            tuning.validate(src)
            opts.append((objective(src),src))
        except (ValueError,ArithmeticError): continue
    if not opts: return None,before,None
    best=max(opts,key=lambda x:x[0])[1]
    after=quality(best,t,h)
    if not no_regression(before,after) or not improves(before,after): return None,before,after
    return best,before,after
def record(result):
    result={**result,"at":store.now(),"epoch":time.time()}
    history=store.setting("autonomy_history",[])
    store.set_setting("autonomy_last",result)
    store.set_setting("autonomy_history",([result]+history)[:30])
    store.log("autonomous evolution",result["status"]+": "+result.get("detail","")[:150])
    return result
def verify_active(expected,t,h,before):
    if evolution.digest(tuning.source())!=expected: raise ValueError("Active source hash mismatch")
    actual=quality(tuning.source(),t,h)
    if not no_regression(before,actual) or not improves(before,actual): raise ValueError("Post-activation score regression")
    for topic in store.setting("topics",[])[:3]:
        store.search(topic,limit=3)
    return actual
def monitor(t,h):
    # Re-evaluate the last automatic deployment against later feedback only when enough evidence exists.
    d=store.setting("autonomy_deployment",{})
    if not d or evolution.digest(tuning.source())!=d.get("hash") or not evolution.BACK.exists() or len(h)<5: return None
    previous=evolution.BACK.read_text()
    if evolution.digest(previous)!=d.get("previous_hash"): return None
    current=quality(tuning.source(),t,h); prior=quality(previous,t,h)
    if current["feedback_holdout"]+1e-9<prior["feedback_holdout"]:
        evolution.atomic(tuning.ACTIVE,previous)
        store.set_setting("autonomy_deployment",{})
        store.set_setting("autonomy_enabled",False)
        return record({"status":"rolled back","detail":"New validation feedback favored previous code; automatic updates paused.","before":current,"after":prior})
    return None
def cycle():
    if not RUN_LOCK.acquire(blocking=False): return {"status":"busy"}
    try:
        if not enabled(): return {"status":"disabled"}
        t,h=feedback_pairs(store.feedback_rows())
        lt,lh=library_pairs()
        # Keep user ratings separate for monitoring; self-supervised pairs supplement training only.
        with evolution.LOCK:
            if not enabled(): return {"status":"disabled"}
            if evolution.get().get("status") in ("pending","passed"): return record({"status":"skipped","detail":"Manual proposal awaits review."})
            rollback=monitor(t,h)
            if rollback: return rollback
            base=tuning.source(); previous_hash=evolution.digest(base)
        # Model gets only training metrics, never held-out metrics or samples.
        extra=model_candidate(base,{"synthetic_train":measure(base,TRAIN),"training_pairs":len(t)+len(lt)})
        best,before,after=select(base,t+lt,h,extra)
        if best and lh and measure(best,lh)<measure(base,lh):
            return record({"status":"no improvement","detail":"Independent library validation proxy regressed.","before":before,"after":after})
        if not best: return record({"status":"no improvement","detail":"Validation gate did not show a strict improvement without regression.","before":before,"after":after})
        tested=interpreter_test(best)
        if tested["status"]=="passed" and not config.CLOUD:tested=evolution.sandbox(best)
        if tested["status"]!="passed":
            return record({"status":"sandbox failed","detail":tested.get("detail","Docker test failed")[:300],"before":before,"after":after})
        with evolution.LOCK:
            if not enabled() or tuning.source()!=base or evolution.get().get("status") in ("pending","passed"):
                return record({"status":"cancelled","detail":"Paused or source/manual proposal changed during testing."})
            expected=evolution.digest(best)
            evolution.atomic(evolution.BACK,base)
            evolution.atomic(tuning.ACTIVE,best)
            try:
                actual=verify_active(expected,t+lt,h,before)
                store.set_setting("autonomy_deployment",{"hash":expected,"previous_hash":previous_hash,"before":before,"after":actual})
                return record({"status":"deployed","detail":"Generated ranking source passed validation and "+("restricted interpreter checks" if config.CLOUD else "Docker sandbox")+"; applied atomically.","before":before,"after":actual,"hash":expected,"source":best,"previous_source":base,"test_mode":"interpreter" if config.CLOUD else "Docker","library_training_pairs":len(lt),"library_validation_pairs":len(lh)})
            except Exception as e:
                evolution.atomic(tuning.ACTIVE,base)
                store.set_setting("autonomy_deployment",{})
                store.set_setting("autonomy_enabled",False)
                return record({"status":"rolled back","detail":"Post-activation check failed; previous code restored and updates paused: "+type(e).__name__})
    except Exception as e:
        return record({"status":"error","detail":type(e).__name__+": "+str(e)[:200]})
    finally: RUN_LOCK.release()
def due():
    return enabled() and time.time()-store.setting("autonomy_last",{}).get("epoch",0)>=INTERVAL
def worker(stop):
    while not stop.wait(15):
        try:
            if due(): cycle()
        except Exception as e: store.log("autonomy worker error",type(e).__name__)
def cloud_rollback():
    if not cloud_available():raise ValueError("Cloud ranking improvement is not enabled.")
    with evolution.LOCK:
        store.set_setting("autonomy_enabled",False)
        d=store.setting("autonomy_deployment",{})
        if not d or not evolution.BACK.exists() or evolution.digest(tuning.source())!=d.get("hash"):raise ValueError("No matching automatic revision to roll back.")
        prev=evolution.BACK.read_text()
        if evolution.digest(prev)!=d.get("previous_hash"):raise ValueError("Previous revision hash mismatch.")
        tuning.validate(prev);evolution.atomic(tuning.ACTIVE,prev)
        store.set_setting("autonomy_deployment",{})
        return record({"status":"rolled back","detail":"Previous ranking source restored. Automatic updates paused."})

def manual_rollback():
    store.set_setting("autonomy_enabled",False)
    with evolution.LOCK:
        p=evolution.rollback()
        store.set_setting("autonomy_deployment",{})
        return p
