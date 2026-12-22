"""Automatic, budgeted fixed-answer diagnostics; not a fluency certificate."""
import os,time,json,hashlib,threading
from datetime import datetime,timezone
from . import config,store,languages,runtime_mode,skill_lab
LOCK=threading.Lock()
def case_rows():
    try:p,_=runtime_mode.resolve()
    except ValueError:p=""
    return skill_lab.rows(include_imported=not config.CLOUD and p=="native" and runtime_mode.options()["local"])
def cases():
    return [(i,k,q,a) for i,k,skill,q,a,source in case_rows()]
def init():
    with store.connect() as c:c.execute("""CREATE TABLE IF NOT EXISTS language_assessments (
    model TEXT NOT NULL, test TEXT NOT NULL, language TEXT NOT NULL, result TEXT NOT NULL,
    attempted REAL NOT NULL, PRIMARY KEY(model,test))""")
def model_key():
    p,m=runtime_mode.resolve()
    if p=="native":
        from . import training
        m=m+"@"+(training.active_id() or "base")
    return p+"/"+m
def allowed():
    if not config.BACKGROUND_RESEARCH or store.setting("paused",False) or not store.setting("language_learning_enabled",True):return False
    mode=os.getenv("NEXORA_AUTO_ASSESS","auto").lower()
    if mode=="0" or not store.setting("assessment_enabled",True):return False
    try:p,m=runtime_mode.resolve()
    except ValueError:return False
    if p=="native":
        from . import native
        return native.status()["ready"]
    if p=="ollama":return mode=="1" and runtime_mode.options()["local"]
    if p=="independent":return mode=="1" and runtime_mode.options()["independent"]
    return config.ONLINE and p=="openrouter" and bool(os.getenv("OPENROUTER_API_KEY")) and (mode=="1" or m=="openrouter/free" or m.endswith(":free"))
def budget():return min(24,max(1,int(os.getenv("NEXORA_ASSESS_DAILY","6"))))
def usage():
    day=datetime.now(timezone.utc).date().isoformat()
    s=store.setting("assessment_usage",{})
    return day,int(s.get("count",0)) if s.get("day")==day else 0
def status():
    try:key=model_key()
    except ValueError:key="unavailable"
    with store.connect() as c:
        rows=[dict(r) for r in c.execute("SELECT * FROM language_assessments WHERE model=?",(key,))]
    active_rows=case_rows()
    active_ids={x[0] for x in active_rows}
    rows=[r for r in rows if r["test"] in active_ids]
    byid={r["test"]:r for r in rows}
    bylang=skill_lab.summarize(active_rows,byid)
    _,used=usage()
    return {"enabled":allowed(),"model":key,"cases":len(active_rows),"completed":sum(r["result"] in ("passed","failed") for r in rows),"passed":sum(r["result"]=="passed" for r in rows),"failed":sum(r["result"]=="failed" for r in rows),"unavailable":sum(r["result"]=="unavailable" for r in rows),"daily_used":used,"daily_limit":budget(),"coverage":bylang,"running":LOCK.locked(),"last":store.setting("assessment_last",{}),"curated_items":len(skill_lab.fixed()),"imported_items":len(active_rows)-len(skill_lab.fixed()),"tested_subjects":sum(bool(v["passed"]+v["failed"]) for k,v in bylang.items() if k!="guard"),"sample_complete_subjects":sum(v["stage"]=="all available samples passed" for k,v in bylang.items() if k!="guard")}
def cycle():
    if not allowed():return {"status":"disabled"}
    if not LOCK.acquire(False):return {"status":"busy"}
    try:
        day,used=usage()
        if used>=budget():return {"status":"daily budget reached"}
        key=model_key();now=time.time()
        with store.connect() as c:rows={r["test"]:dict(r) for r in c.execute("SELECT * FROM language_assessments WHERE model=?",(key,))}
        item=skill_lab.choose_item(case_rows(),rows,now)
        if not item:return {"status":"waiting"}
        ident,lang,skill,question,answers,source=item
        if not allowed():return {"status":"disabled"}
        store.set_setting("assessment_usage",{"day":day,"count":used+1})
        result="unavailable"
        try:
            from . import engine
            messages=[{"role":"system","content":"Return only the answer requested, without explanation."},{"role":"user","content":question}]
            if source=="flores+":
                # Imported benchmark text never crosses into a cloud provider, even if Settings
                # changes between choosing a case and starting inference.
                from . import native
                if config.CLOUD or config.PROVIDER!="native" or runtime_mode.resolve()[0]!="native":raise RuntimeError("Local evaluation only")
                with engine.GPU_LOCK:answer=native.run("chat",{"messages":messages})
            else:answer=engine.infer(messages)
            if model_key()==key:result="passed" if languages.normalized(answer) in {languages.normalized(a) for a in answers} else "failed"
        except Exception:pass
        with store.connect() as c:c.execute("INSERT OR REPLACE INTO language_assessments VALUES (?,?,?,?,?)",(key,ident,lang,result,now))
        msg={"status":result,"language":lang,"skill":skill,"source":source,"model":key};store.set_setting("assessment_last",msg)
        return msg
    finally:LOCK.release()
