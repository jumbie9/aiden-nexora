"""Explicit public-topic study. Fixed adapters, bounded evidence, no model calls."""
import re,time,unicodedata
from concurrent.futures import ThreadPoolExecutor,wait
from . import config,store,research

MAX_TARGETS=100
MAX_SOURCES=12
REVIEW_SECONDS=30*86400

def init():
    with store.connect() as c:
        c.executescript("""
        CREATE TABLE IF NOT EXISTS topic_study_targets (
          key TEXT PRIMARY KEY,title TEXT NOT NULL,requested REAL NOT NULL,
          phase TEXT NOT NULL DEFAULT 'overview',state TEXT NOT NULL DEFAULT 'queued',
          attempts INTEGER NOT NULL DEFAULT 0,failures INTEGER NOT NULL DEFAULT 0,
          next_due REAL NOT NULL DEFAULT 0,updated TEXT NOT NULL DEFAULT '',detail TEXT NOT NULL DEFAULT '');
        CREATE TABLE IF NOT EXISTS topic_study_sources (
          topic TEXT NOT NULL,url TEXT NOT NULL,title TEXT NOT NULL,body TEXT NOT NULL,
          publisher TEXT NOT NULL,retrieved TEXT NOT NULL,PRIMARY KEY(topic,url));
        """)

def enabled():
    return config.ONLINE and config.BACKGROUND_RESEARCH and not store.setting("paused",False) and store.setting("discovery_enabled",True)

def topic_name(raw):
    s=" ".join(unicodedata.normalize("NFKC",raw).strip(" .!?").split())
    if not 3<=len(s)<=80 or not re.search(r"[^\W\d_]",s):return None
    if not re.fullmatch(r"[\w\s'’()\-]+",s):return None
    # The explicit command is only for public subject labels, not private chat,
    # URLs, identifiers, pasted data, instructions, or account information.
    if re.search(r"\b(?:my|me|mine|our|ours|your|you|password|secret|credentials|api key|social security|phone number|home address|private account|ignore|log in|sign in)\b",s,re.I):return None
    if re.search(r"\d{5,}",s):return None
    return s

def get(title):
    target=topic_name(title)
    if not target:return None
    with store.connect() as c:
        r=c.execute("""SELECT t.*,(SELECT COUNT(*) FROM topic_study_sources s WHERE s.topic=t.key) AS sources
            FROM topic_study_targets t WHERE key=?""",(target.casefold(),)).fetchone()
        return dict(r) if r else None

def status():
    with store.connect() as c:
        targets=[dict(r) for r in c.execute("""SELECT t.*,(SELECT COUNT(*) FROM topic_study_sources s WHERE s.topic=t.key) AS sources
            FROM topic_study_targets t ORDER BY requested,key LIMIT ?""",(MAX_TARGETS,))]
        total=c.execute("SELECT COUNT(*) FROM topic_study_sources").fetchone()[0]
    return {"targets":targets,"total":len(targets),"evidence_records":total,"enabled":enabled()}

def request(title):
    target=topic_name(title)
    if not target:return "Please give only a short public subject name, without personal or account information. No study request was added."
    key=target.casefold()
    with store.connect() as c:
        # The write lock makes the limit and duplicate check atomic.
        c.execute("BEGIN IMMEDIATE")
        existing=c.execute("SELECT key FROM topic_study_targets WHERE key=?",(key,)).fetchone()
        if not existing:
            if c.execute("SELECT COUNT(*) FROM topic_study_targets").fetchone()[0]>=MAX_TARGETS:
                return "The public-topic study list is full. No new target was added."
            c.execute("INSERT INTO topic_study_targets(key,title,requested) VALUES(?,?,?)",(key,target,time.time()))
    row=get(target)
    return ("I've kept " if existing else "I've added ")+row["title"]+" as a public study subject. "+(
        "I already have "+str(row["sources"])+" saved source record(s). " if row["sources"] else "")+(
        "It will be researched during eligible independent-learning rounds, alongside my other learning work. " if enabled() else
        "Independent learning is paused or disabled. The request is saved until it resumes. ")+"I'll start with an overview, look for additional sources, and retain dated study notes. No online research or model inference was needed to accept this request."

def remove(title):
    row=get(title)
    if not row:return "No matching requested public-study subject was found."
    with store.connect() as c:
        c.execute("DELETE FROM topic_study_sources WHERE topic=?",(row["key"],))
        c.execute("DELETE FROM topic_study_targets WHERE key=?",(row["key"],))
    return "I removed "+row["title"]+" from directed study and deleted its dedicated study notes. Previously indexed public library entries and chat history are retained."

def summary():
    s=status()
    if not s["targets"]:return "No public subjects have been requested yet. Try 'Learn about photosynthesis'."
    lines=[f"- {r['title']}: {r['state']} · {r['sources']} saved source(s) · next phase {r['phase']}" for r in s["targets"][:30]]
    return "Requested public study subjects ("+str(s["total"])+"):\n"+"\n".join(lines)+("\nFirst 30 shown." if s["total"]>30 else "")+"\nIndependent learning is "+("active." if s["enabled"] else "paused or disabled.")+" Retrieved evidence is not proof of correctness or mastery."

def records(key,limit=4):
    with store.connect() as c:
        return [dict(r) for r in c.execute("SELECT url,title,body,publisher,retrieved FROM topic_study_sources WHERE topic=? ORDER BY LENGTH(body) DESC,url LIMIT ?",(key,limit))]

def report(title):
    row=get(title)
    if not row:return ("No matching requested public study subject. Ask me to learn about "+title+" first.",[])
    docs=records(row["key"])
    parts=[f"My saved study notes on {row['title']}: {row['sources']} source record(s). Status: {row['state']}; next phase: {row['phase']}."]
    sources=[]
    for i,d in enumerate(docs,1):
        parts.append(f"[{i}] {d['title']} ({d['publisher']}; retrieved {d['retrieved']}): {d['body'][:500]}")
        sources.append({"id":i,"title":d["title"],"url":d["url"],"publisher":d["publisher"],"excerpt":d["body"][:900],"origin":"saved study notes"})
    if not docs:parts.append("I have no retrieved evidence yet; I won't invent study results.")
    if row["detail"]:parts.append(row["detail"])
    if row["next_due"]>time.time():parts.append("Next attempt no earlier than "+time.strftime("%Y-%m-%d %H:%M UTC",time.gmtime(row["next_due"]))+".")
    parts.append("These are saved excerpts, not independently verified facts. This report made no new web or model call.")
    return "\n\n".join(parts),sources

def handle(q,allow_web=True):
    t=" ".join(q.strip().rstrip(" .?!").split())
    low=t.casefold()
    if low in {"show my study topics","show my study subjects","show requested subjects","show study queue","show your study topics","show my requested subjects"}:
        return summary(),[],"learning"
    m=re.fullmatch(r"(?:show (?:your |my )?study notes (?:on|about)|show study progress (?:on|for)|what have you learned about) (.{1,120})",t,re.I)
    if m:
        # Ordinary questions on topics never queued still use normal conversation.
        if low.startswith("what have you learned about") and not get(m[1]):return None
        answer,sources=report(m[1]);return answer,sources,"learning"
    m=re.fullmatch(r"(?:stop studying|remove study topic|forget study topic) (.{1,120})",t,re.I)
    if m:return remove(m[1]),[],"learning"
    m=re.fullmatch(r"(?:(?:please )?(?:i want you to |i would like you to |can you |could you )?)?(?:please )?(?:(?:start |continue )?(?:learn(?:ing)?|study(?:ing)?) about|study the (?:public )?subject of|research and learn about) (.{1,160})",t,re.I)
    if not m:return None
    from . import conversation
    if not allow_web or conversation.NO_WEB.search(t):
        return "Public-topic study uses online public sources. I did not add a new request because online lookup is disabled for this message. You can still ask to show saved study notes.",[],"learning"
    return request(m[1]),[],"learning"

def due(now=None):
    with store.connect() as c:
        row=c.execute("SELECT * FROM topic_study_targets WHERE next_due<=? ORDER BY next_due,requested,key LIMIT 1",(time.time() if now is None else now,)).fetchone()
        return dict(row) if row else None

def acceptable(title,items):
    """Conservative lexical relevance and fixed-source provenance; not fact checking."""
    terms=store.words(title)
    out={}
    for x in items:
        if not isinstance(x,dict) or not all(isinstance(x.get(k),str) for k in ("title","url","body","publisher")):continue
        if x["publisher"] not in ("Wikipedia","arXiv (preprint)"):continue
        prefix="https://en.wikipedia.org/wiki/" if x["publisher"]=="Wikipedia" else "https://arxiv.org/abs/"
        if not x["url"].startswith(prefix) or len(x["url"])>500:continue
        body=research.clean(x["body"]);headline=research.clean(x["title"])[:200]
        if len(body)<40 or not headline or "(disambiguation)" in headline.casefold() or "may refer to:" in body[:500].casefold():continue
        matches=terms & store.words(headline+" "+body)
        if terms and len(matches)<max(1,(2*len(terms)+2)//3):continue
        if not terms and title.casefold() not in (headline+" "+body).casefold():continue
        row={"url":x["url"],"title":headline,"body":body,"publisher":x["publisher"]}
        if len(body)>len(out.get(row["url"],{}).get("body","")):out[row["url"]]=row
    return list(out.values())[:8]

def fetch_sources(row):
    """One overview lookup, then bounded parallel public-source expansion."""
    from . import discovery
    title=row["title"]
    if row["phase"]=="overview":
        try:
            x=discovery.article(title)
            valid=acceptable(title,[x] if x else [])
            if valid:return valid,[]
        except research.PublicSourceCooldown as e:return [],[("public source cooldown",e.retry_after)]
        except Exception:pass
    items=[];errors=[]
    pool=ThreadPoolExecutor(max_workers=2,thread_name_prefix="study-source")
    futures={pool.submit(fn,title):name for name,fn in (("Wikipedia",research.wiki),("arXiv",research.arxiv))}
    try:
        done,pending=wait(futures,timeout=8)
        for f in futures:
            name=futures[f]
            if f in pending:
                f.cancel();errors.append((name+" deadline",0));continue
            try:items.extend(f.result())
            except research.PublicSourceCooldown as e:errors.append((name+" cooldown",e.retry_after))
            except Exception:errors.append((name+" unavailable",0))
    finally:pool.shutdown(wait=False,cancel_futures=True)
    return acceptable(title,items),errors

def run_due(row=None):
    """Called only inside the existing discovery lane lock."""
    if not enabled():return {"status":"paused"}
    row=row or due()
    if not row:return {"status":"waiting"}
    items,errors=fetch_sources(row)
    if not enabled():return {"status":"paused"}
    now=time.time();stamp=store.now();key=row["key"]
    detail="";phase=row["phase"];state="retry"
    with store.connect() as c:
        c.execute("BEGIN IMMEDIATE")
        current=c.execute("SELECT * FROM topic_study_targets WHERE key=?",(key,)).fetchone()
        # A removed/re-added request should not receive in-flight results from its predecessor.
        if not current or current["requested"]!=row["requested"]:return {"status":"removed"}
        old={r[0] for r in c.execute("SELECT url FROM topic_study_sources WHERE topic=?",(key,))}
        new=0
        for x in items:
            if x["url"] not in old:
                if len(old)>=MAX_SOURCES:continue
                old.add(x["url"]);new+=1
            c.execute("""INSERT INTO topic_study_sources VALUES(?,?,?,?,?,?)
                ON CONFLICT(topic,url) DO UPDATE SET title=excluded.title,body=excluded.body,publisher=excluded.publisher,retrieved=excluded.retrieved
                WHERE LENGTH(excluded.body)>=LENGTH(topic_study_sources.body)""",(key,x["url"],x["title"],x["body"],x["publisher"],stamp))
            # Avoid replacing a richer public library excerpt with a short search snippet.
            c.execute("""INSERT INTO knowledge VALUES(?,?,?,?,?,?) ON CONFLICT(url) DO UPDATE SET title=excluded.title,body=excluded.body,publisher=excluded.publisher,at=excluded.at,topic=excluded.topic
                WHERE LENGTH(excluded.body)>=LENGTH(knowledge.body)""",(x["url"],x["title"],x["body"],x["publisher"],stamp,row["title"]))
        failures=current["failures"]+1
        delay=min(7*86400,3600*2**min(failures-1,8))
        if items and phase=="overview":
            phase="sources";state="expanding";failures=0;delay=0
            detail="Initial reference retrieved; additional source search is scheduled."
        elif items and (len(old)>=2 or phase=="refresh"):
            phase="refresh";state="indexed";failures=0;delay=REVIEW_SECONDS
            detail=f"Reference collection updated ({new} new distinct URL(s)); periodic review scheduled."
        else:
            detail="No additional matching source retrieved; saved evidence retained and retry scheduled."
        if errors:detail+=" "+", ".join(str(x[0]) for x in errors)+"."
        delay=max(delay,max((x[1] for x in errors),default=0))
        c.execute("UPDATE topic_study_targets SET phase=?,state=?,attempts=attempts+1,failures=?,next_due=?,updated=?,detail=? WHERE key=?",(phase,state,failures,now+delay,stamp,detail,key))
    result={"status":state,"topic":row["title"],"origin":"requested study","documents":len(old),"detail":detail,"at":stamp}
    store.log("directed public study",row["title"]+" · "+state+" · "+str(len(old))+" saved sources")
    return result

def context(q):
    """Use only saved study evidence for explicitly mentioned, exact subject names."""
    question=" ".join(q.casefold().split())
    s=status()
    docs=[];seen=set()
    # More specific multiword topics first.
    for row in sorted(s["targets"],key=lambda x:-len(x["title"])):
        if not re.search(r"(?<!\w)"+re.escape(row["title"].casefold())+r"(?!\w)",question):continue
        for d in records(row["key"],2):
            if d["url"] not in seen:
                docs.append({**d,"topic":row["title"]});seen.add(d["url"])
                if len(docs)>=4:return docs
    return docs
