"""Self-directed public-topic discovery. Topic titles are data, not instructions."""
import json,re,time,threading
from urllib.parse import quote
from . import config,store,research,crawler,cognition,study

LOCK=threading.Lock()
API="https://en.wikipedia.org/w/api.php"
MAX_TOPICS=5000
# A bootstrap only if public discovery is unavailable and the knowledge library is empty.
# Not user-assigned subjects; selected automatically, once each.
BOOTSTRAP=("Atmospheric circulation","Computational linguistics","Photosynthesis","History of mathematics","Ocean currents","Materials science","Music theory","Planetary geology","Public health history","Optics")
def normalize(title):
    if not isinstance(title,str):return None
    title=" ".join(title.strip().split())
    if not 3<=len(title)<=120 or not re.search(r"[A-Za-z]",title):return None
    if re.search(r"https?://|[@<>]|\\|\b(?:log in|sign up|privacy policy|terms of service|page not found|home page|cookie policy)\b",title,re.I):return None
    if title.lower() in {"home","login","index","news","about","contact","welcome","search","main page"}:return None
    return title
def init():
    with store.connect() as c:
        c.execute("""CREATE TABLE IF NOT EXISTS discovered_topics(
        key TEXT PRIMARY KEY, title TEXT NOT NULL, origin TEXT NOT NULL, state TEXT NOT NULL,
        discovered REAL NOT NULL, attempted REAL NOT NULL DEFAULT 0, documents INTEGER NOT NULL DEFAULT 0, details TEXT NOT NULL DEFAULT '')""")
        c.execute("UPDATE discovered_topics SET state='queued' WHERE state='running'")
def enabled():
    return config.BACKGROUND_RESEARCH and config.ONLINE and not store.setting("paused",False) and store.setting("discovery_enabled",True)
def add(titles,origin):
    count=0
    with store.connect() as c:
        size=c.execute("SELECT COUNT(*) FROM discovered_topics WHERE state='queued'").fetchone()[0]
        for raw in titles:
            title=normalize(raw)
            if not title or size>=MAX_TOPICS:continue
            n=c.execute("INSERT OR IGNORE INTO discovered_topics(key,title,origin,state,discovered) VALUES (?,?,?,'queued',?)",(title.casefold(),title,origin,time.time())).rowcount
            size+=n;count+=n
    return count
def discover_public():
    raw=research.get(API,{"action":"query","list":"random","rnnamespace":"0","rnlimit":"12","rnfilterredir":"nonredirects","format":"json","maxlag":"5"})
    data=json.loads(raw)
    return [x.get("title") for x in data.get("query",{}).get("random",[]) if isinstance(x,dict)]
def from_library():
    # Only indexed public document titles, not chat text or user-supplied topic labels.
    with store.connect() as c:
        rows=c.execute("SELECT title,publisher,url FROM knowledge ORDER BY at DESC LIMIT 250").fetchall()
    return [r["title"] for r in rows if research.evidence([{"title":r["title"],"publisher":r["publisher"],"url":r["url"],"body":"title"}])]
def count_state(state):
    with store.connect() as c:return c.execute("SELECT COUNT(*) FROM discovered_topics WHERE state=?",(state,)).fetchone()[0]
def choose():
    """Prefer unexplored public subjects and diversify from the recent research history."""
    with store.connect() as c:
        queue=c.execute("SELECT * FROM discovered_topics WHERE state='queued' ORDER BY discovered LIMIT 300").fetchall()
        recent=c.execute("SELECT title FROM discovered_topics WHERE attempted>0 ORDER BY attempted DESC LIMIT 10").fetchall()
        titles=c.execute("SELECT title FROM knowledge ORDER BY at DESC LIMIT 500").fetchall()
    if not queue:return None
    recent_terms=[store.words(r["title"]) for r in recent]
    known=[store.words(r["title"]) for r in titles]
    try:estimates=cognition.scores() if cognition.enabled() else {}
    except Exception:estimates={}
    def priority(row):
        terms=store.words(row["title"])
        similarity=max((len(terms&t)/max(1,len(terms|t)) for t in recent_terms),default=0)
        covered=sum(1 for t in known if terms and len(terms&t)/len(terms)>=.8)
        # Public random discoveries introduce new branches, library titles deepen existing branches.
        origin_bonus=1 if row["origin"]=="public discovery" else 0
        return (similarity,covered,-origin_bonus,-estimates.get(row["origin"],0.5),row["discovered"],row["key"])
    return dict(min(queue,key=priority))
def article(title):
    """Read the public article introduction directly, if available."""
    raw=research.get(API,{"action":"query","prop":"extracts","exintro":"1","explaintext":"1","exchars":"1800","redirects":"1","titles":title,"format":"json","maxlag":"5"})
    data=json.loads(raw)
    for p in data.get("query",{}).get("pages",{}).values():
        t=normalize(p.get("title"))
        body=research.clean(p.get("extract",""))
        if t and body and "missing" not in p:
            return {"url":"https://en.wikipedia.org/wiki/"+quote(t.replace(" ","_")),"title":t,"body":body,"publisher":"Wikipedia"}
    return None
def status():
    with store.connect() as c:
        counts={r[0]:r[1] for r in c.execute("SELECT state,COUNT(*) FROM discovered_topics GROUP BY state")}
        rows=[dict(r) for r in c.execute("SELECT title,origin,state,attempted,documents,details FROM discovered_topics WHERE attempted>0 ORDER BY attempted DESC LIMIT 20")]
    return {"directed_study":study.status(),"enabled":enabled(),"configured":store.setting("discovery_enabled",True),"online":config.ONLINE,"background_configured":config.BACKGROUND_RESEARCH,"running":LOCK.locked(),"counts":counts,"interval_seconds":config.INTERVAL,"recent":rows,"last":store.setting("discovery_last",{})}
def configure(on):
    if on and not config.BACKGROUND_RESEARCH:raise ValueError("Set AETHER_BACKGROUND_RESEARCH=1 in server configuration first.")
    if on and not config.ONLINE:raise ValueError("Enable internet access in server configuration first.")
    store.set_setting("discovery_enabled",bool(on))
    return status()
def cycle():
    if not enabled():return {"status":"paused"}
    if not LOCK.acquire(blocking=False):return {"status":"busy"}
    row=None;forecast=None
    try:
        # Share the existing discovery worker rather than opening an unbounded
        # extra network lane. Alternate directed study with independent discovery.
        directed=study.due()
        if directed and not store.setting("discovery_last_directed",False):
            store.set_setting("discovery_last_directed",True)
            result=study.run_due(directed)
            if "topic" in result:store.set_setting("discovery_last",result)
            return result
        store.set_setting("discovery_last_directed",False)
        # Discover more public subjects when the queue is low; keep the learning branch diverse.
        if count_state("queued")<16 or time.time()-store.setting("discovery_last_public_attempt",0)>=3600:
            store.set_setting("discovery_last_public_attempt",time.time())
            try:add(discover_public(),"public discovery")
            except Exception as e:store.log("topic discovery","Public discovery unavailable: "+type(e).__name__)
        add(from_library(),"library discovery")
        if count_state("queued")==0:add(BOOTSTRAP,"bootstrap")
        row=choose()
        if not row:return {"status":"queue exhausted","detail":"Waiting for new public topics"}
        if not enabled():return {"status":"paused"}
        with store.connect() as c:c.execute("UPDATE discovered_topics SET state='running',attempted=? WHERE key=?",(time.time(),row["key"]))
        title=row["title"];records=[];errors=[]
        try:forecast=cognition.begin(title,row["origin"])
        except Exception:forecast=None
        # Search public sources, then fetch an article extract independently of the chat model.
        candidates,errs=research.research(title);records.extend(candidates);errors.extend(errs)
        if enabled():
            try:
                extract=article(title)
                if extract:
                    store.add([extract],title);records.append(extract)
            except Exception as e:errors.append("Article extract unavailable: "+type(e).__name__)
        valid=research.evidence(records)
        add([r["title"] for r in valid],"related subject")
        if crawler.enabled():
            for r in valid:
                try:crawler.enqueue(r["url"])
                except ValueError:pass
        try:cognition.finish(forecast,len(valid),interrupted=not enabled())
        except Exception:pass
        state="learned" if valid else "no sources"
        detail="Indexed source excerpts (not verified facts)" if valid else "No evidence retrieved"
        if errors:detail+="; "+"; ".join(errors)[:240]
        with store.connect() as c:c.execute("UPDATE discovered_topics SET state=?,documents=?,details=? WHERE key=?",(state,len(valid),detail,row["key"]))
        result={"status":state,"topic":title,"origin":row["origin"],"documents":len(valid),"detail":detail,"at":store.now()}
        store.set_setting("discovery_last",result);store.log("independent learning",title+" · "+state+" · "+str(len(valid))+" sources")
        return result
    except Exception as e:
        try:cognition.finish(forecast,0,interrupted=True)
        except Exception:pass
        if row:
            with store.connect() as c:c.execute("UPDATE discovered_topics SET state='no sources',details=? WHERE key=?",(type(e).__name__,row["key"]))
        result={"status":"error","detail":type(e).__name__,"at":store.now()}
        store.set_setting("discovery_last",result);return result
    finally:LOCK.release()
