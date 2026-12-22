"""Experimental global-workspace-inspired telemetry and learning forecast.
Measurable system state, not an implementation or test of subjective experience.
No model calls, network access, private user text, shell, or authority to change controls.
"""
import os,time,threading,json,math
from . import config,store
LOCK=threading.RLock()
INTERVAL=max(30,min(600,int(os.getenv("NEXORA_COGNITION_SECONDS","60"))))
ORIGINS={"public discovery","library discovery","bootstrap","related subject","other"}
MODULES={"conversation","tools","discovery","feedback","system"}
MODES={"conversation","research","weather","memory","calculator","news","quote","capabilities","workspace"}
def init():
    with store.connect() as c:c.executescript("""
    CREATE TABLE IF NOT EXISTS cognitive_events(id INTEGER PRIMARY KEY AUTOINCREMENT, at TEXT, epoch REAL, module TEXT, event TEXT, detail TEXT, salience INTEGER);
    CREATE TABLE IF NOT EXISTS cognitive_predictions(id INTEGER PRIMARY KEY AUTOINCREMENT, at TEXT, origin TEXT, topic TEXT, probability REAL, outcome INTEGER, finished TEXT, status TEXT);
    CREATE TABLE IF NOT EXISTS cognitive_origin_stats(origin TEXT PRIMARY KEY, trials INTEGER NOT NULL, successes INTEGER NOT NULL, loss REAL NOT NULL);
    CREATE TABLE IF NOT EXISTS cognitive_snapshot(id INTEGER PRIMARY KEY CHECK(id=1), data TEXT NOT NULL);
    """)
def recover():
    init()
    with store.connect() as c:c.execute("UPDATE cognitive_predictions SET status='interrupted',finished=? WHERE status='pending'",(store.now(),))
def enabled():
    return os.getenv("NEXORA_COGNITION","1")=="1" and store.setting("cognition_enabled",True)
def event(module,kind,detail,salience=1):
    if module not in MODULES:raise ValueError("Unknown workspace module")
    # Caller supplies fixed telemetry strings/statistics only, never chat prompts.
    with LOCK,store.connect() as c:
        c.execute("INSERT INTO cognitive_events(at,epoch,module,event,detail,salience) VALUES (?,?,?,?,?,?)",(store.now(),time.time(),module,kind[:60],detail[:250],max(1,min(5,int(salience)))))
        c.execute("DELETE FROM cognitive_events WHERE id NOT IN (SELECT id FROM cognitive_events ORDER BY id DESC LIMIT 500)")
def normalize_origin(origin):return origin if origin in ORIGINS else "other"
def probability(origin):
    with store.connect() as c:
        r=c.execute("SELECT trials,successes FROM cognitive_origin_stats WHERE origin=?",(normalize_origin(origin),)).fetchone()
    return (1+(r["successes"] if r else 0))/(2+(r["trials"] if r else 0))
def scores():
    with store.connect() as c:
        return {r["origin"]:(1+r["successes"])/(2+r["trials"]) for r in c.execute("SELECT * FROM cognitive_origin_stats")}
def begin(topic,origin):
    if not enabled():return None
    origin=normalize_origin(origin)
    with LOCK,store.connect() as c:
        r=c.execute("SELECT trials,successes FROM cognitive_origin_stats WHERE origin=?",(origin,)).fetchone()
        p=(1+(r["successes"] if r else 0))/(2+(r["trials"] if r else 0))
        # Public research subject only, never a user chat or instruction.
        ident=c.execute("INSERT INTO cognitive_predictions(at,origin,topic,probability,status) VALUES (?,?,?,?, 'pending')",(store.now(),origin,topic[:120],p)).lastrowid
    event("discovery","goal selected","Public research goal selected; predicted chance of retrieving evidence: "+str(round(p*100))+"%",4)
    return ident
def finish(ident,documents,interrupted=False):
    if ident is None:return
    with LOCK,store.connect() as c:
        c.execute("BEGIN IMMEDIATE")
        r=c.execute("SELECT * FROM cognitive_predictions WHERE id=? AND status='pending'",(ident,)).fetchone()
        if not r:return
        if interrupted:
            c.execute("UPDATE cognitive_predictions SET finished=?,status='interrupted' WHERE id=?",(store.now(),ident))
        else:
            outcome=int(documents>0);loss=(r["probability"]-outcome)**2
            c.execute("UPDATE cognitive_predictions SET outcome=?,finished=?,status='resolved' WHERE id=?",(outcome,store.now(),ident))
            c.execute("""INSERT INTO cognitive_origin_stats VALUES (?,1,?,?)
            ON CONFLICT(origin) DO UPDATE SET trials=trials+1,successes=successes+excluded.successes,loss=loss+excluded.loss""",(r["origin"],outcome,loss))
        c.execute("DELETE FROM cognitive_predictions WHERE status!='pending' AND id NOT IN (SELECT id FROM cognitive_predictions ORDER BY id DESC LIMIT 500)")
    event("discovery","goal result","Research interrupted; no score recorded" if interrupted else "Received "+str(max(0,int(documents)))+" source records; forecast updated (not fact verification).",4 if documents else 5)
def observe_chat(result):
    if not enabled():return
    mode=result.get("mode","weather" if result.get("weather") else "conversation")
    if mode not in MODES:mode="conversation"
    event("conversation" if mode=="conversation" else "tools","response completed",mode+" response; "+str(len(result.get("sources",[])))+" source records",3 if mode=="conversation" else 4)
def focus(rows,now=None):
    now=time.time() if now is None else now
    # Limited-capacity broadcast: most salient recent event after recency decay.
    current=[r for r in rows if 0<=now-r["epoch"]<=900]
    return max(current,key=lambda r:(r["salience"]*math.exp(-(now-r["epoch"])/300),r["id"]),default=None)
def status():
    with store.connect() as c:
        rows=[dict(r) for r in c.execute("SELECT * FROM cognitive_events ORDER BY id DESC LIMIT 50")]
        recent=[dict(r) for r in c.execute("SELECT at,origin,topic,probability,outcome,status,finished FROM cognitive_predictions ORDER BY id DESC LIMIT 12")]
        stats=[dict(r) for r in c.execute("SELECT * FROM cognitive_origin_stats ORDER BY origin")]
        snap=c.execute("SELECT data FROM cognitive_snapshot WHERE id=1").fetchone()
        pending=c.execute("SELECT COUNT(*) FROM cognitive_predictions WHERE status='pending'").fetchone()[0]
    trials=sum(r["trials"] for r in stats); wins=sum(r["successes"] for r in stats)
    return {"enabled":enabled(),"interval_seconds":INTERVAL,"focus":focus(rows),"recent_events":rows[:12],"recent_predictions":recent,"pending":pending,"trials":trials,"successes":wins,"brier_score":round(sum(r["loss"] for r in stats)/trials,4) if trials else None,"by_origin":[{"origin":r["origin"],"trials":r["trials"],"successes":r["successes"],"estimated_probability":round((r["successes"]+1)/(r["trials"]+2),4)} for r in stats],"snapshot":json.loads(snap[0]) if snap else None,"interpretation":"Operational telemetry and predictions about retrieving public evidence, not subjective experience or factual accuracy."}
def tick():
    if not enabled():return {"status":"disabled"}
    with LOCK,store.connect() as c:
        snap={"at":store.now(),"provider":config.PROVIDER,"profile":config.PROFILE,"web_enabled":bool(config.ONLINE),"conversations":c.execute("SELECT COUNT(*) FROM chat").fetchone()[0],"knowledge_records":c.execute("SELECT COUNT(*) FROM knowledge").fetchone()[0],"completed_predictions":c.execute("SELECT COALESCE(SUM(trials),0) FROM cognitive_origin_stats").fetchone()[0]}
        c.execute("INSERT OR REPLACE INTO cognitive_snapshot VALUES (1,?)",(json.dumps(snap),))
    from . import metacognition
    metacognition.tick()
    event("system","self-monitor","Refreshed measured application state",1)
    return {"status":"updated","snapshot":snap}
def configure(on):
    if on and os.getenv("NEXORA_COGNITION","1")!="1":raise ValueError("Enable AETHER_COGNITION=1 in server configuration first.")
    store.set_setting("cognition_enabled",bool(on))
    return status()
def worker(stop):
    while not stop.is_set():
        try:tick()
        except Exception as e:store.log("workspace error",type(e).__name__)
        stop.wait(INTERVAL)
def context():
    if not enabled():return {}
    s=status()
    from . import metacognition
    return {"self_model":metacognition.context(),"focus": {k:s["focus"][k] for k in ("module","event","detail")} if s["focus"] else None,"snapshot":s["snapshot"],"research_forecasts_resolved":s["trials"],"research_retrieval_successes":s["successes"],"note":"Observed application state, not emotions, thoughts or proof of consciousness."}
def describe():
    s=status();f=s["focus"];r=s["recent_predictions"][0] if s["recent_predictions"] else None
    return ("My experimental cognitive workspace is "+("enabled" if s["enabled"] else "paused")+". "+
        ("Current operational focus: "+f["module"]+" — "+f["detail"]+". " if f else "No recent focus signal. ")+
        ("Latest public research goal: "+r["topic"]+" ("+r["status"]+"). " if r else "No research forecast recorded yet. ")+
        f"I have resolved {s['trials']} evidence-retrieval forecasts; {s['successes']} returned at least one source. "+
        ("Mean Brier prediction error: "+str(s["brier_score"])+". " if s["brier_score"] is not None else "")+
        "These are measured internal processes, not subjective experience. I do not know whether an AI could become conscious.")
