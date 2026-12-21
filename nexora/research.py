"""Only fixed public endpoints. No arbitrary URL fetching or private data access."""
import re, html, concurrent.futures, threading, time, json
from email.utils import parsedate_to_datetime
import xml.etree.ElementTree as ET
from urllib.parse import quote, urlencode, urlsplit
import httpx
from .config import ONLINE
from . import store, crawler
HEADERS={"User-Agent":"AidenAether/2.9 (personal research; contact local administrator)"}
def clean(s):
    return re.sub(r"\s+"," ",html.unescape(re.sub(r"<[^>]*>"," ",s or ""))).strip()[:1800]
# A shared public-API gate prevents all background lanes combined from
# stampeding Wikimedia. Other fixed public sources retain their own behavior.
WIKI_SLOTS=threading.BoundedSemaphore(4)
WIKI_LOCK=threading.Lock()
WIKI_COOLDOWN_UNTIL=0.0

class PublicSourceCooldown(RuntimeError):
    def __init__(self,retry_after):
        self.retry_after=max(60,retry_after)
        super().__init__("Public source requested a cooldown")

def _delay(response):
    raw=response.headers.get("Retry-After","") if response is not None else ""
    if raw.isdecimal() and len(raw)<=10:seconds=int(raw)
    else:
        try:seconds=parsedate_to_datetime(raw).timestamp()-time.time()
        except (ValueError,TypeError,OverflowError):seconds=0
    return max(60,seconds)

def _extend_wiki_cooldown(seconds):
    global WIKI_COOLDOWN_UNTIL
    with WIKI_LOCK:WIKI_COOLDOWN_UNTIL=max(WIKI_COOLDOWN_UNTIL,time.monotonic()+seconds)

def get(url,params=None):
    if urlsplit(url).hostname!="en.wikipedia.org":return _get(url,params)
    with WIKI_SLOTS:
        with WIKI_LOCK:remaining=WIKI_COOLDOWN_UNTIL-time.monotonic()
        if remaining>0:raise PublicSourceCooldown(remaining)
        try:raw=_get(url,params)
        except httpx.HTTPStatusError as error:
            if error.response.status_code in (429,503):
                delay=_delay(error.response);_extend_wiki_cooldown(delay)
                raise PublicSourceCooldown(delay) from None
            raise
        # Wikimedia maxlag/ratelimited may be encoded in an HTTP 200 JSON error.
        if params and params.get("format")=="json":
            try:code=json.loads(raw).get("error",{}).get("code")
            except (ValueError,AttributeError,TypeError):code=None
            if code in ("maxlag","ratelimited","readonly"):
                _extend_wiki_cooldown(60)
                raise PublicSourceCooldown(60)
        return raw

def _get(url,params=None):
    with httpx.Client(timeout=httpx.Timeout(5,connect=3), follow_redirects=False, headers=HEADERS) as c:
        with c.stream("GET",url,params=params) as resp:
            resp.raise_for_status()
            buf=bytearray()
            for chunk in resp.iter_bytes():
                buf.extend(chunk)
                if len(buf)>1_500_000: raise ValueError("Response too large")
            return bytes(buf)
def wiki(q):
    import json
    data=json.loads(get("https://en.wikipedia.org/w/api.php",{"action":"query","list":"search","srsearch":q,"srlimit":4,"format":"json"}))
    return [{"url":"https://en.wikipedia.org/wiki/"+quote(x["title"].replace(" ","_")), "title":x["title"],"body":clean(x.get("snippet","")),"publisher":"Wikipedia"} for x in data["query"]["search"]]
def arxiv(q):
    ns={"a":"http://www.w3.org/2005/Atom"}
    data=ET.fromstring(get("https://export.arxiv.org/api/query",{"search_query":"all:"+ '"'+q.replace('"','')[:100]+'"',"max_results":3}))
    out=[]
    for x in data.findall("a:entry",ns):
        url=x.findtext("a:id","",ns).replace("http://","https://",1)
        if url.startswith("https://arxiv.org/abs/"):
            out.append({"url":url,"title":clean(x.findtext("a:title","",ns)),"body":clean(x.findtext("a:summary","",ns)),"publisher":"arXiv (preprint)"})
    return out
def research(q):
    if not ONLINE or store.setting("paused",False): return [],["Research disabled or paused"]
    items=[]; errors=[]
    pool=concurrent.futures.ThreadPoolExecutor(max_workers=2)
    futures={pool.submit(fn,q):name for name,fn in (("wiki",wiki),("arxiv",arxiv))}
    try:
        done,pending=concurrent.futures.wait(futures,timeout=8)
        for f in futures:
            name=futures[f]
            if f in pending:
                errors.append(name+": research deadline reached; continuing with available knowledge")
                f.cancel()
            else:
                try: items.extend(x for x in f.result() if x["body"] and x["title"])
                except Exception as e: errors.append(name+": "+type(e).__name__)
    finally:
        pool.shutdown(wait=False,cancel_futures=True)
    store.add(items,q)
    store.log("research",f"{len(items)} source records; "+", ".join(errors))
    return items,errors
def evidence(items):
    # Provenance check, NOT factual verification. Independently sourced does not mean corroborated.
    seen=set(); good=[]
    for x in items:
        if x["url"] in seen: continue
        seen.add(x["url"])
        valid=x["url"].startswith(("https://en.wikipedia.org/wiki/","https://arxiv.org/abs/"))
        if x.get("publisher","").startswith("Public web · "):
            try:valid=crawler.canonical(x["url"])==x["url"]
            except ValueError:valid=False
        if valid and x["body"].strip():good.append(x)
    return good[:8]


def next_topic(topics,now_epoch):
    """Oldest attempted configured topic first; break ties by least library coverage."""
    attempts=store.setting("topic_attempts",{})
    with store.connect() as c:
        counts={r[0]:r[1] for r in c.execute("SELECT topic,COUNT(*) FROM knowledge GROUP BY topic")}
    unique=list(dict.fromkeys(topics))
    return min(unique,key=lambda t:(attempts.get(t,0),counts.get(t,0))) if unique else None

def mark_attempt(topic,topics,now_epoch):
    attempts=store.setting("topic_attempts",{})
    attempts={t:attempts[t] for t in topics if t in attempts}
    attempts[topic]=now_epoch
    store.set_setting("topic_attempts",attempts)
