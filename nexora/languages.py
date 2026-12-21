"""Bounded, resumable language study; catalogs are targets, not claims of fluency."""
import json,re,time,threading,unicodedata,os
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from functools import lru_cache
from urllib.parse import quote
from . import config,store,research
DATA=Path(__file__).with_name("language_data")
API="https://en.wikipedia.org/w/api.php"
LOCK=threading.Lock()
ACTIVE_LOCK=threading.Lock()
ACTIVE={"targets":[], "fetching":[]}

def _bounded_env(name, default, low, high):
    try:return min(high,max(low,int(os.getenv(name,str(default)))))
    except (TypeError,ValueError):return default

def batch_limits():
    # Eight targets per round by default; small cloud-safe fetch pool.
    size=_bounded_env("NEXORA_LANGUAGE_BATCH",8,1,24)
    parallel=_bounded_env("NEXORA_LANGUAGE_PARALLEL",2 if config.CLOUD else 4,1,4)
    return size,min(size,parallel)

class StudyRateLimited(RuntimeError):pass

def _retry_after(error):
    if isinstance(error,research.PublicSourceCooldown):return max(config.INTERVAL,error.retry_after)
    response=getattr(error,"response",None)
    if not isinstance(error,StudyRateLimited) and getattr(response,"status_code",None) not in (429,503):
        return 0
    # No immediate retries and no attempt to bypass server-imposed restrictions.
    return max(config.INTERVAL,research._delay(response))

def cooldown_seconds():
    return max(0,int(store.setting("language_cooldown_until",0)-time.time()+0.999))

def active_batch():
    with ACTIVE_LOCK:return {k:list(v) for k,v in ACTIVE.items()}

PRIORITY="eng spa fra deu por ita hin cmn jpn kor arb rus tam ben urd tur vie yue pan tel mar guj kan mal tha ind swa nld pol ell ukr heb fas ron ces swe nob dan fin hun nep sin msa fil afr amh hau yor zul som lat ase bfi".split()
CODE_DIRECT={"sql","html","css","assembly language","webassembly","llvm ir","xml","yaml","json","toml","markdown","latex","graphql","sparql","xpath","xquery","xslt","regex","vhdl","verilog","systemverilog","glsl","hlsl","wgsl","opencl c","cuda c++","metal shading language","make","cmake","gradle","bash","powershell","batch file","fish","z shell","sed","awk","visual basic .net","matlab"}
@lru_cache(maxsize=1)
def catalog():
    human=json.loads((DATA/"iso_639-3.json").read_text(encoding="utf8"))["639-3"]
    code=json.loads((DATA/"programming.json").read_text())
    rows=[]
    for x in human:
        if x["scope"]!="I":continue
        k=x["alpha_3"];name=x["name"]
        priority=PRIORITY.index(k) if k in PRIORITY else 1000
        rows.append((k,"human",name,priority))
    for i,name in enumerate(code):rows.append(("code:"+name.casefold(),"computer",name,i))
    return rows
@lru_cache(maxsize=1)
def starters():return json.loads((DATA/"starter.json").read_text(encoding="utf8"))
# Explicit aliases resolve to catalog IDs, never to arbitrary web destinations.
ALIASES={
    "guyana creole":"gyn","guyanese":"gyn","guyanese creole":"gyn",
    "guyanese creolese":"gyn","creolese":"gyn","guyanese patwa":"gyn",
    "guyanese patois":"gyn","guyanese dialect":"gyn","guyanese english creole":"gyn",
    "guyanese creole english":"gyn",
    "jamaican patwa":"jam","jamaican patois":"jam","jamaican creole":"jam",
    "mandarin":"cmn","mandarin chinese":"cmn","modern standard arabic":"arb",
}
def init():
    with store.connect() as c:
        c.execute("""CREATE TABLE IF NOT EXISTS language_curriculum(
          id TEXT PRIMARY KEY,kind TEXT NOT NULL,name TEXT NOT NULL,priority INTEGER NOT NULL,
          attempts INTEGER NOT NULL DEFAULT 0, next_due REAL NOT NULL DEFAULT 0,
          state TEXT NOT NULL DEFAULT 'queued', excerpt TEXT NOT NULL DEFAULT '', url TEXT NOT NULL DEFAULT '',
          detail TEXT NOT NULL DEFAULT '', updated TEXT NOT NULL DEFAULT '',
          benchmark TEXT NOT NULL DEFAULT 'not tested', benchmark_model TEXT NOT NULL DEFAULT '')""")
        c.execute("""CREATE TABLE IF NOT EXISTS language_requests(
          id TEXT PRIMARY KEY REFERENCES language_curriculum(id), requested_at REAL NOT NULL)""")
        c.executemany("INSERT OR IGNORE INTO language_curriculum(id,kind,name,priority) VALUES (?,?,?,?)",catalog())
def enabled():
    return config.BACKGROUND_RESEARCH and config.ONLINE and not store.setting("paused",False) and store.setting("language_learning_enabled",True)
def configure(on):
    if on and not (config.BACKGROUND_RESEARCH and config.ONLINE):raise ValueError("Set AETHER_BACKGROUND_RESEARCH=1 and enable web access first.")
    store.set_setting("language_learning_enabled",bool(on));return status()
def model_tests_enabled():
    import os
    return os.getenv("NEXORA_LANGUAGE_BENCHMARK","0")=="1"
def counts():
    with store.connect() as c:
        return {kind:{**{"queued":0,"indexed":0,"retry":0},**{r[0]:r[1] for r in c.execute("SELECT state,COUNT(*) FROM language_curriculum WHERE kind=? GROUP BY state",(kind,))}} for kind in ("human","computer")}
def status():
    tally=counts()
    batch_size,parallel=batch_limits()
    active=active_batch()
    with store.connect() as c:
        recent=[dict(x) for x in c.execute("SELECT id,name,kind,state,attempts,detail,updated,benchmark,benchmark_model,url FROM language_curriculum WHERE attempts>0 ORDER BY updated DESC,id LIMIT 15")]
        tested=c.execute("SELECT COUNT(*) FROM language_curriculum WHERE benchmark='sample passed'").fetchone()[0]
        requested_count=c.execute("SELECT COUNT(*) FROM language_requests").fetchone()[0]
        requested=[dict(x) for x in c.execute("""SELECT l.id,l.name,l.kind,l.state,l.attempts,l.next_due,l.url,l.updated,l.detail
            FROM language_requests r JOIN language_curriculum l ON l.id=r.id ORDER BY r.requested_at,l.id LIMIT 30""")]
    return {"requested_targets":requested,"requested_count":requested_count,"enabled":enabled(),"configured":store.setting("language_learning_enabled",True),"background_configured":config.BACKGROUND_RESEARCH,"online":config.ONLINE,
            "counts":tally,"running":LOCK.locked(),"recent":recent,"last":store.setting("language_last",{}),"last_batch":store.setting("language_last_batch",{}),"batch_size":batch_size,"parallel_fetches":parallel,"active_batch":active,"cooldown_seconds":cooldown_seconds(),"interval_seconds":config.INTERVAL,"model_tests":model_tests_enabled(),"sample_passes":tested,"starter_samples":len(starters())}
def choose(now,first=None,sequence=None,exclude=()):
    first=first or store.setting("language_next_kind","human")
    if first not in ("human","computer"):first="human"
    weak=[]
    # Periodic attention to a weak sample without sacrificing broad first-pass coverage.
    sequence=store.setting("language_sequence",0) if sequence is None else sequence
    if sequence%4==3:
        try:
            from . import proficiency
            current=proficiency.model_key()
            with store.connect() as c:weak=[r[0] for r in c.execute("SELECT language FROM language_assessments WHERE model=? AND result='failed' AND language!='guard' GROUP BY language ORDER BY COUNT(*) DESC,language LIMIT 50",(current,))]
        except Exception:weak=[]
    excluded=tuple(exclude)
    skip=(" AND id NOT IN ("+",".join("?" for _ in excluded)+")") if excluded else ""
    with store.connect() as c:
        for kind in (first,"computer" if first=="human" else "human"):
            if weak:
                marks=",".join("?" for _ in weak)
                r=c.execute("SELECT * FROM language_curriculum WHERE kind=? AND id IN ("+marks+") AND (attempts=0 OR (state='indexed' AND updated<=?) OR next_due<=?)"+skip+" ORDER BY priority,id LIMIT 1",(kind,*weak,time.strftime("%Y-%m-%dT%H:%M:%S",time.gmtime(now-86400)),now,*excluded)).fetchone()
                if r:return dict(r)
            # New targets take precedence over retries and refreshes so uncommon languages
            # cannot be permanently crowded out by frequent failures on common ones.
            r=c.execute("SELECT * FROM language_curriculum WHERE kind=? AND next_due<=?"+skip+
                " ORDER BY CASE WHEN attempts=0 THEN 0 WHEN state='indexed' THEN 2 ELSE 1 END,priority,next_due,id LIMIT 1",
                (kind,now,*excluded)).fetchone()
            if r:return dict(r)

def choose_batch(now,limit):
    first=store.setting("language_next_kind","human")
    sequence=store.setting("language_sequence",0)
    rows=[]
    # Reserve at most half of each regular batch for explicit priorities. Each
    # language retains its existing due date and the shared source cooldown.
    with store.connect() as c:
        priorities=[dict(x) for x in c.execute("""SELECT l.* FROM language_requests r
            JOIN language_curriculum l ON l.id=r.id WHERE l.next_due<=?
            ORDER BY CASE WHEN l.attempts=0 THEN 0 ELSE 1 END,
            l.updated,r.requested_at,l.id""",(now,))]
    budget=max(1,limit//2)
    for i in range(limit):
        selected={x["id"] for x in rows}
        due=[x for x in priorities if x["id"] not in selected] if budget else []
        # The first requested target enters the next round even when its
        # category differs from the previous round's alternating cursor.
        row=next((x for x in due if x["kind"]==first),None)
        if not row and i==0 and due:row=due[0]
        if row:budget-=1
        else:row=choose(now,first=first,sequence=sequence+i,exclude=selected)
        if not row:break
        rows.append(row)
        first="computer" if row["kind"]=="human" else "human"
    return rows
def title_for(row):
    name=row["name"]
    if row["id"]=="gyn":return "Guyanese Creole"
    if row["id"]=="cmn":return "Mandarin Chinese"
    if row["id"]=="arb":return "Modern Standard Arabic"
    if row["id"]=="eng":return "English language"
    if row["kind"]=="human":
        return name if "language" in name.casefold() or "sign language" in name.casefold() else name+" language"
    return name if name.casefold() in CODE_DIRECT else name+" (programming language)"
def normalized(s):return " ".join(unicodedata.normalize("NFKC",s).casefold().split()).strip(" .!?。")
def get_lesson(row):
    title=title_for(row)
    raw=research.get(API,{"action":"query","prop":"extracts","explaintext":"1","redirects":"1","titles":title,"format":"json","maxlag":"5"})
    payload=json.loads(raw)
    if payload.get("error",{}).get("code") in ("maxlag","ratelimited","readonly"):raise StudyRateLimited("Public source requested a pause")
    for p in payload.get("query",{}).get("pages",{}).values():
        if "missing" in p or "invalid" in p:continue
        t=p.get("title","");body=p.get("extract","")
        if not isinstance(t,str) or not isinstance(body,str) or len(t)>200 or len(body)<120:continue
        if "may refer to:" in body[:500].casefold() or "(disambiguation)" in t.casefold():continue
        # Redirects can lead to unrelated subjects; require name or expected title in the source title.
        name=normalized(row["name"]);expected=normalized(title);actual=normalized(t)
        extra={"creolese","guyanese creole english"} if row["id"]=="gyn" else set()
        if actual not in {expected,name,*extra} and not actual.startswith(name+" "):continue
        # Include a bounded excerpt from an actual grammar/syntax section when available.
        intro=body.split("\n==",1)[0]
        sections=re.split(r"\n={2,6}\s*([^=\n]+?)\s*={2,6}\s*\n",body)
        preferred=("grammar","phonology","writing system","morphology","syntax","vocabulary") if row["kind"]=="human" else ("syntax","examples","example","features","type system","semantics")
        excerpt=research.clean(intro)[:650]
        for i in range(1,len(sections)-1,2):
            if any(k in sections[i].casefold() for k in preferred):
                part=research.clean(sections[i+1])[:1050]
                if part:excerpt+="\n"+sections[i].strip()+": "+part;break
        if len(excerpt)<120:continue
        return {"url":"https://en.wikipedia.org/wiki/"+quote(t.replace(" ","_")),"title":t,"body":excerpt[:1800],"publisher":"Wikipedia"}
    return None
def benchmark(row):
    sample=starters().get(row["id"])
    if not model_tests_enabled() or not sample:return "not tested",""
    from . import engine,runtime_mode
    try:
        provider,model=runtime_mode.resolve()
        answer=engine.infer([{"role":"system","content":"Answer this short test exactly as requested. Return only the answer, no explanation."},{"role":"user","content":sample["question"]}])
        result="sample passed" if normalized(answer) in {normalized(a) for a in sample["answers"]} else "sample failed"
        return result,provider+"/"+model
    except Exception:return "test unavailable",""
def expand_programming():
    """Periodic discovery of additional explicitly labeled programming-language pages."""
    if time.time()-store.setting("language_expand_at",0)<86400:return
    store.set_setting("language_expand_at",time.time())
    params={"action":"query","list":"categorymembers","cmtitle":"Category:Programming languages","cmnamespace":"0","cmlimit":"50","format":"json","maxlag":"5"}
    cursor=store.setting("language_expand_cursor","")
    if isinstance(cursor,str) and 0<len(cursor)<500:params["cmcontinue"]=cursor
    try:
        data=json.loads(research.get(API,params))
        with store.connect() as c:
            size=c.execute("SELECT COUNT(*) FROM language_curriculum WHERE kind='computer'").fetchone()[0]
            for row in data.get("query",{}).get("categorymembers",[]):
                t=row.get("title","")
                if not isinstance(t,str) or not t.endswith(" (programming language)") or len(t)>100 or any(x in t for x in ("<",">","/","\\","\n")):continue
                name=t[:-len(" (programming language)")]
                if not name or size>=2000:continue
                size+=c.execute("INSERT OR IGNORE INTO language_curriculum(id,kind,name,priority) VALUES (?,'computer',?,1000)",("code:"+name.casefold(),name)).rowcount
        next_cursor=data.get("continue",{}).get("cmcontinue","")
        store.set_setting("language_expand_cursor",next_cursor if isinstance(next_cursor,str) and len(next_cursor)<500 else "")
    except Exception as e:store.log("language catalog discovery",type(e).__name__)
def _running(cancel=None):
    return not (cancel and cancel.is_set()) and enabled()

def _fetch(row,cancel,rate_limited):
    if rate_limited.is_set() or not _running(cancel):return None,"",True,0
    label={"id":row["id"],"name":row["name"],"kind":row["kind"]}
    with ACTIVE_LOCK:ACTIVE["fetching"].append(label)
    try:
        try:return get_lesson(row),"",False,0
        except Exception as e:
            # Stop launching new requests during this batch if Wikimedia asks us to
            # slow down. Started requests may finish; the next round keeps normal pacing.
            delay=_retry_after(e)
            if delay:rate_limited.set()
            return None,type(e).__name__,False,delay
    finally:
        with ACTIVE_LOCK:
            ACTIVE["fetching"]=[x for x in ACTIVE["fetching"] if x["id"]!=row["id"]]

def _commit_lesson(row,record,error,mark,model):
    attempt=row["attempts"]+1
    state="indexed" if record or row["excerpt"] else "retry"
    wait=86400*30 if record else min(86400*7,3600*2**min(attempt,7))
    detail="Reference excerpt indexed; not a proficiency test" if record else "No matching source; retry scheduled"+(": "+error if error else "")
    # One coordinator commits; all fetched records use separate SQLite transactions, and
    # a failed refresh keeps the old excerpt rather than erasing it.
    if record:store.add([record],row["name"]+" "+row["kind"]+" language curriculum")
    with store.connect() as c:c.execute("""UPDATE language_curriculum SET attempts=?,next_due=?,state=?,excerpt=?,url=?,detail=?,updated=?,benchmark=?,benchmark_model=? WHERE id=?""",
        (attempt,time.time()+wait,state,record["body"] if record else row["excerpt"],record["url"] if record else row["url"],detail,store.now(),mark,model,row["id"]))
    store.set_setting("language_next_kind","computer" if row["kind"]=="human" else "human")
    store.set_setting("language_sequence",store.setting("language_sequence",0)+1)
    result={"status":"indexed" if record else "retry scheduled","name":row["name"],"kind":row["kind"],"detail":detail,"sample":mark}
    store.set_setting("language_last",result);store.log("language curriculum",row["name"]+" · "+detail)
    return result

def _batch(limit,parallel,cancel=None):
    if not _running(cancel):return {"status":"paused","results":[]}
    if not LOCK.acquire(False):return {"status":"busy","results":[]}
    results=[];rows=[];rate_limited=threading.Event();retry_after=0
    try:
        remaining=cooldown_seconds()
        if remaining:return {"status":"rate limited","retry_after_seconds":remaining,"results":[]}
        rows=choose_batch(time.time(),limit)
        if not rows:return {"status":"waiting","results":[]}
        with ACTIVE_LOCK:ACTIVE["targets"]=[{"id":r["id"],"name":r["name"],"kind":r["kind"]} for r in rows]
        # Fetch concurrently, but keep database writes and optional model benchmarks in
        # the coordinator. No language ID can be selected twice in this batch.
        benchmark_used=False
        with ThreadPoolExecutor(max_workers=min(parallel,len(rows)),thread_name_prefix="language-fetch") as pool:
            futures=[pool.submit(_fetch,r,cancel,rate_limited) for r in rows]
            for row,future in zip(rows,futures):
                record,error,skipped,delay=future.result()
                retry_after=max(retry_after,delay)
                if skipped or not _running(cancel):continue
                record=record if record and research.evidence([record]) else None
                mark,model=row["benchmark"],row["benchmark_model"]
                # Starter inference was optional before. Do not multiply its calls
                # by the number of languages (separate daily assessments are unchanged).
                if record and not benchmark_used and model_tests_enabled() and starters().get(row["id"]):
                    benchmark_used=True
                    mark,model=benchmark(row)
                if not _running(cancel):continue
                results.append(_commit_lesson(row,record,error,mark,model))
        if retry_after:store.set_setting("language_cooldown_until",time.time()+retry_after)
        if any(r["kind"]=="computer" for r in results) and _running(cancel) and not rate_limited.is_set():expand_programming()
        result={"status":"paused" if not _running(cancel) else "rate limited" if rate_limited.is_set() else "completed",
                "at":store.now(),"selected":len(rows),"attempted":len(results),"retry_after_seconds":cooldown_seconds(),
                "indexed":sum(r["status"]=="indexed" for r in results),
                "retry":sum(r["status"]=="retry scheduled" for r in results),
                "results":results}
        store.set_setting("language_last_batch",result)
        return result
    finally:
        with ACTIVE_LOCK:ACTIVE["targets"]=[];ACTIVE["fetching"]=[]
        LOCK.release()

def batch_cycle(cancel=None):
    """Normal automatic/manual study: mix human and programming targets per round."""
    size,parallel=batch_limits()
    return _batch(size,parallel,cancel)

def cycle():
    """Legacy one-target method retained for callers that explicitly request it."""
    result=_batch(1,1)
    return result["results"][0] if result["results"] else {"status":result["status"]}
def _target_name(text):
    return re.sub(r"^(?:the |in )+","",normalized(text)).strip(" \"'")

def resolve_target(text):
    """Return matching catalog rows. No fuzzy guesses or uncatalogued web queries."""
    name=_target_name(text)
    # Historical British Guiana spelling, current Guyana spelling, and dialect terms.
    if re.fullmatch(r"(?:patwa|patois|creole|creolese|dialect|vernacular)(?: language)? (?:of|from|in) (?:british )?gu[yi]ana",name) or re.fullmatch(r"(?:british )?gu[yi]ana(?:n|ese)? (?:patwa|patois|creole|creolese|dialect)",name):
        name="guyanese creole"
    alias=ALIASES.get(name)
    with store.connect() as c:
        # Expanded computer targets are also accepted.
        entries=[dict(x) for x in c.execute("SELECT * FROM language_curriculum")]
    if alias:return [r for r in entries if r["id"]==alias]
    exact=[r for r in entries if normalized(r["name"])==name]
    if exact:return exact
    if name.endswith(" language"):
        return resolve_target(name[:-9])
    if name.endswith(" programming"):
        return [r for r in entries if r["kind"]=="computer" and normalized(r["name"])==name[:-12]]
    if re.fullmatch(r"iso(?: 639-3)? [a-z]{3}",name):
        return [r for r in entries if r["id"]==name.split()[-1]]
    return []

def requested_summary():
    s=status()
    if not s["requested_targets"]:return "No specific languages are prioritized yet. Ask me to learn a language by name."
    now=time.time()
    lines=[]
    for r in s["requested_targets"]:
        state="reference indexed" if r["state"]=="indexed" else "waiting for retry" if r["state"]=="retry" else "queued"
        when="due for study" if r["next_due"]<=now else "next scheduled study: "+time.strftime("%Y-%m-%d %H:%M UTC",time.gmtime(r["next_due"]))
        lines.append(f"- {r['name']} ({r['id']}): {state}; {when}"+(f"; source: {r['url']}" if r["url"] else ""))
    return ("Your requested language priorities ("+str(s["requested_count"])+"):\n"+"\n".join(lines)+
            ("\nFirst 30 displayed." if s["requested_count"]>30 else "")+
            "\nBackground language study is "+("active." if s["enabled"] else "paused or disabled.")+
            " Indexed references do not establish proficiency.")

def learning_request(q):
    """Accept an explicit, catalog-resolved study request without inference or networking."""
    t=normalized(q)
    if t in {"show my requested languages","show requested languages","show requested learning targets","show language priorities","what languages did i ask you to learn","show my learning requests"}:
        return requested_summary()
    m=re.fullmatch(r"(?:(?:please )?(?:i want you to |i would like you to |can you |could you |would you )?)?(?:please )?(?:(?:start |continue |prioriti[sz]e |focus on )?(?:learning|studying)|(?:start to |continue to )?(?:learn|study)) (.{1,140})",t)
    if not m:return None
    target=_target_name(m[1])
    # General knowledge requests belong to the normal chat/research route.
    if target.startswith(("about ","how ","to ","from ","what ","why ")):return None
    if target in {"patwa","patois","creole","patwa language","patois language","creole language"}:
        return "Which variety would you like me to study? For example, Guyanese Creole (Guyanese patwa) or Jamaican Creole (Jamaican patwa). I have not selected a language yet."
    rows=resolve_target(target)
    if not rows:
        if re.search(r"\b(?:language|dialect|patwa|patois|creole|creolese|programming)\b",target):
            return "I could not match that name to a language in my curriculum. Please give its specific name or ISO 639-3 code (for example, ISO 639-3 gyn for Guyanese Creole). I have not queued an unverified target."
        return None
    if len(rows)!=1:
        return "More than one language matches that name. Please specify which one: "+", ".join(r["name"]+" ("+r["id"]+")" for r in rows[:8])+"."
    r=rows[0]
    with store.connect() as c:
        added=c.execute("INSERT OR IGNORE INTO language_requests(id,requested_at) VALUES(?,?)",(r["id"],time.time())).rowcount
    label="Guyanese Creole (Creolese / Guyanese patwa, ISO 639-3: gyn)" if r["id"]=="gyn" else r["name"]
    answer=("I've added " if added else "I've kept ")+label+" as a priority in my language study queue. "
    if r["state"]=="indexed":answer+="I already have an indexed reference"+(" ("+r["url"]+")" if r["url"] else "")+". "
    if r["next_due"]>time.time():answer+="The existing scheduled study/retry time is preserved. "
    elif cooldown_seconds():answer+="It will be eligible when the public-source cooldown ends. "
    else:answer+="It is eligible for the next study batch. "
    if not enabled():answer+="Background study is paused or disabled; resume it in Admin Lab when online study is available. "
    else:answer+="I'll study it alongside other languages as resources allow. "
    return answer+"I'll report actual reference retrieval separately; queuing a language does not mean I can speak it yet."

def study_report(q):
    """Local, dated report on a specific catalog language, not model inference."""
    m=re.fullmatch(r"(?:show (?:my |your )?language study notes (?:on|about)|what have you learned about|show language study progress (?:on|for)) (.{1,140})",normalized(q))
    if not m:return None
    rows=resolve_target(m[1])
    if len(rows)!=1:return None
    r=rows[0]
    label="Guyanese Creole (Creolese / Guyanese patwa, ISO 639-3: gyn)" if r["id"]=="gyn" else r["name"]
    parts=[f"My recorded study of {label}: {r['state']}; {r['attempts']} reference retrieval attempt(s)."]
    sources=[]
    if r["excerpt"] and r["url"]:
        parts.append(f"Saved reference excerpt ({r['updated']}): "+r["excerpt"][:900])
        sources=[{"id":1,"title":r["name"],"url":r["url"],"publisher":"Wikipedia","excerpt":r["excerpt"][:900],"origin":"saved language reference"}]
    else:parts.append("I have not retrieved a matching reference yet.")
    if r["detail"]:parts.append(r["detail"]+".")
    if r["next_due"]>time.time():parts.append("Next scheduled study no earlier than "+time.strftime("%Y-%m-%d %H:%M UTC",time.gmtime(r["next_due"]))+".")
    parts.append("This reports stored evidence, not fluency. No new web lookup or model inference was used.")
    return "\n\n".join(parts),sources,"language_learning"

def skill_question(q):
    s=normalized(q)
    return bool(re.fullmatch(r"(?:what|which|how many) (?:human |spoken |natural |computer |coding |programming )?languages? (?:do|can|have) you (?:know|speak|learned|understand|use|code in|program in|write|write code in)(?: already)?",s) or re.fullmatch(r"(?:do you know|can you speak|can you understand) (?:any |all |other )?(?:human |spoken |computer |programming )?languages",s) or s in {"show language learning progress","language learning status","show your languages","list your languages","are you learning languages","are you on auto learning","is auto learning on","is autolearning on","are you learning on your own"})
def describe():
    from . import proficiency,training
    s=status();h=s["counts"]["human"];c=s["counts"]["computer"];a=proficiency.status();t=training.status()
    return (f"I can attempt multilingual conversation, translation, and code generation using my selected AI model. Capability varies by language and model. My language study is {'active' if s['enabled'] else 'paused or disabled'}. "
        f"I schedule up to {s['batch_size']} distinct targets per round, with up to {s['parallel_fetches']} simultaneous reference fetches, alternating human and computer languages when both have due targets. "
        f"I have {sum(h.values()):,} individual human-language targets and {sum(c.values()):,} computer-language/notation targets queued in my curriculum; indexed references: {h['indexed']} human, {c['indexed']} computer. "
        f"I have {s['starter_samples']} built-in example/test cards and {s['sample_passes']} recorded narrow model-test passes (not fluency). "
        "Try asking me to translate a sentence into Spanish, Hindi, Mandarin, or another language, or write Python, JavaScript, Java, Rust or SQL. I will attempt it without pretending I have mastered it. Background study adds searchable reference material, not new neural-network weights. "+f"Automatic diagnostic samples: {a['passed']} passed of {a['completed']} completed out of {a['cases']} for {a['model']}. {a.get('tested_subjects',0)} language/notation targets have observed samples; this is not mastery. Local adapter training is {'enabled' if t['enabled'] else 'inactive'}; {'a verified adapter is selected' if t['active'] else 'no trained adapter is selected'}.")
def context(q):
    # Static names/aliases only, never derive background search inputs from private chat.
    # Avoid general accidental matches to common words like 'go', 'r', 'c', or 'rust'.
    text=normalized(q)
    linguistic=bool(re.search(r"\b(?:language|languages|translate|translation|speak|say|grammar|pronounc\w*|code|coding|program\w*|syntax|function|script|write|hello)\b",text))
    if not linguistic:return []
    candidates=[]
    with store.connect() as c:
        entries=[tuple(r) for r in c.execute("SELECT id,kind,name,priority FROM language_curriculum")]
    for k,kind,name,priority in entries:
        n=normalized(name)
        if n not in text:continue
        if len(n)<3 and not re.search(r"\b(?:in|using|language|code)\s+"+re.escape(n)+r"(?!\w)",text):continue
        if re.search(r"(?<!\w)"+re.escape(n)+r"(?!\w)",text):
            candidates.append((k,name,priority))
    for k,n in (("cmn","mandarin"),("cmn","chinese"),("arb","arabic"),("gyn","guyanese"),("gyn","creolese"),("gyn","guyanese patwa"),("gyn","guyanese patois")):
        if re.search(r"\b"+n+r"\b",text):candidates.append((k,n,-1))
    if re.search(r"\b(?:patwa|patois|creole|creolese|dialect)(?: language)? (?:of|from|in) (?:british )?gu[yi]ana\b",text):
        candidates.append(("gyn","Guyanese Creole",-1))
    result=[];ids=set()
    with store.connect() as c:
        for k,name,_ in sorted(candidates,key=lambda x:x[2]):
            if k in ids:continue
            ids.add(k)
            r=c.execute("SELECT name,excerpt,url,state FROM language_curriculum WHERE id=?",(k,)).fetchone()
            example=starters().get(k,{}).get("sample","")
            if r and (example or r["excerpt"]):result.append({"language":r["name"],"reference_excerpt":r["excerpt"],"source":r["url"],"starter_example":example})
            if len(result)>=3:break
    return result
