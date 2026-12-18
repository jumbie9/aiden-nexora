"""Bounded, public HTTPS document crawler. No scripts, credentials, private endpoints or bypassing access controls."""
import html.parser, http.client, ipaddress, re, socket, ssl, time, threading, urllib.parse, urllib.robotparser
from datetime import datetime, timezone
from . import store,config

AGENT="AidenAether"
HEADERS={"User-Agent":AGENT+"/2.7 (personal knowledge crawler)","Accept":"text/html,text/plain","Accept-Encoding":"identity","Connection":"close"}
LOCK=threading.Lock()
LIMIT=250
MAX_QUEUE=10000
MAX_BYTES=400_000
DEFAULT_SEEDS=["https://www.nasa.gov/","https://www.noaa.gov/","https://www.si.edu/","https://www.energy.gov/"]
ROBOTS={}
LAST={}
SAFE_PATH=re.compile(r"(?i)\.(pdf|zip|exe|png|jpg|jpeg|gif|webp|mp4|mp3|css|js|svg|ico|xml|gz|docx?)$")
PRIVATE_PATH=re.compile(r"(?i)(?:^|/)(login|logout|signin|signup|account|checkout|cart|admin|authenticate|oauth|register|password|profile|search|api)(?:/|$)")
def canonical(raw):
    if not isinstance(raw,str) or len(raw)>1800 or any(ord(c)<33 or ord(c)==127 for c in raw):raise ValueError("Invalid public URL")
    p=urllib.parse.urlsplit(raw)
    if p.scheme.lower()!="https" or p.username or p.password or p.port not in (None,443) or not p.hostname: raise ValueError("Only public HTTPS URLs without credentials are supported")
    host=p.hostname.lower().rstrip(".").encode("idna").decode("ascii")
    if "." not in host or host.endswith((".local",".internal",".localhost",".onion",".test",".invalid")):raise ValueError("Private or non-public host")
    try:ipaddress.ip_address(host)
    except ValueError:pass
    else:raise ValueError("IP-literal URLs are not supported")
    path=p.path or "/"
    decoded=urllib.parse.unquote(path)
    if any(ord(c)<32 or ord(c)==127 for c in decoded) or "\\" in decoded or "//" in decoded or any(part in (".","..") for part in decoded.split("/")) or SAFE_PATH.search(decoded) or PRIVATE_PATH.search(decoded):raise ValueError("Unsupported resource or account path")
    # Never carry search queries, tokens or fragments into the crawler.
    return urllib.parse.urlunsplit(("https",host,path,"",""))
def public_ips(host):
    ips=list(dict.fromkeys(row[4][0] for row in socket.getaddrinfo(host,443,type=socket.SOCK_STREAM)))
    if not ips or any(not ipaddress.ip_address(i).is_global or ipaddress.ip_address(i).is_multicast for i in ips):raise ValueError("Non-public DNS destination")
    return ips
def fetch(url):
    p=urllib.parse.urlsplit(canonical(url)); ips=public_ips(p.hostname)
    # Pin the actual connection to the already-validated IP while preserving the hostname for TLS.
    conn=http.client.HTTPSConnection(p.hostname,443,timeout=6,context=ssl.create_default_context())
    conn._create_connection=lambda address,timeout,source_address:socket.create_connection((ips[0],443),timeout,source_address)
    started=time.monotonic()
    try:
        conn.request("GET",p.path,headers=HEADERS)
        r=conn.getresponse(); status=r.status; headers=dict((k.lower(),v) for k,v in r.getheaders())
        if status!=200:return status,headers,b""
        if headers.get("content-encoding","identity").lower()!="identity":raise ValueError("Compressed response not accepted")
        buf=bytearray()
        while True:
            if time.monotonic()-started>12:raise TimeoutError("Document deadline")
            chunk=r.read1(16384)
            if not chunk:break
            buf.extend(chunk)
            if len(buf)>MAX_BYTES:raise ValueError("Document exceeds byte limit")
        return status,headers,bytes(buf)
    finally:conn.close()
def rules(url):
    host=urllib.parse.urlsplit(url).netloc
    cached=ROBOTS.get(host)
    if cached and time.monotonic()-cached[0]<3600:return cached[1]
    r=urllib.robotparser.RobotFileParser()
    status,headers,body=fetch("https://"+host+"/robots.txt")
    LAST[host]=time.monotonic()
    if status==404:r.parse(["User-agent: *","Allow: /"])
    elif status==200 and headers.get("content-type","").startswith("text/plain"):r.parse(body.decode("utf-8","replace").splitlines())
    else:r.parse(["User-agent: *","Disallow: /"])
    if len(ROBOTS)>=1000:ROBOTS.clear()
    ROBOTS[host]=(time.monotonic(),r)
    return r
class Page(html.parser.HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True);self.title=[];self.in_title=False;self.hide=0;self.parts=[];self.links=[];self.noindex=False;self.nofollow=False
    def handle_starttag(self,tag,attrs):
        attrs=dict(attrs)
        if tag in ("script","style","noscript","template","svg"):self.hide+=1
        if tag=="title":self.in_title=True
        if tag=="meta" and (attrs.get("name") or "").lower() in ("robots","aidenaether"):
            directives=(attrs.get("content") or "").lower()
            self.noindex|="noindex" in directives or "none" in directives
            self.nofollow|="nofollow" in directives or "none" in directives
        if tag=="a" and not self.hide and attrs.get("href") and "nofollow" not in (attrs.get("rel") or "").lower() and len(self.links)<100:self.links.append(attrs["href"])
    def handle_endtag(self,tag):
        if tag in ("script","style","noscript","template","svg"):self.hide=max(0,self.hide-1)
        if tag=="title":self.in_title=False
    def handle_data(self,data):
        if self.hide:return
        if self.in_title:self.title.append(data)
        elif len(self.parts)<3000:self.parts.append(data)
def init():
    with store.connect() as c:
        c.execute("CREATE TABLE IF NOT EXISTS crawl_queue(url TEXT PRIMARY KEY, state TEXT NOT NULL, depth INTEGER NOT NULL, day TEXT NOT NULL DEFAULT '', detail TEXT NOT NULL DEFAULT '')")
        c.execute("CREATE TABLE IF NOT EXISTS crawl_daily(day TEXT PRIMARY KEY, attempted INTEGER NOT NULL)")
def day():return datetime.now(timezone.utc).date().isoformat()
def enqueue(url,depth=0):
    url=canonical(url)
    with store.connect() as c:
        if c.execute("SELECT COUNT(*) FROM crawl_queue").fetchone()[0]>=MAX_QUEUE:return False
        return bool(c.execute("INSERT OR IGNORE INTO crawl_queue(url,state,depth) VALUES (?,'queued',?)",(url,depth)).rowcount)
def enabled():return config.BACKGROUND_RESEARCH and config.ONLINE and store.setting("crawler_enabled",False) and not store.setting("paused",False)
def status():
    with store.connect() as c:
        counts={r[0]:r[1] for r in c.execute("SELECT state,COUNT(*) FROM crawl_queue GROUP BY state")}
        row=c.execute("SELECT attempted FROM crawl_daily WHERE day=?",(day(),)).fetchone()
        recent=[dict(r) for r in c.execute("SELECT url,state,detail FROM crawl_queue WHERE state NOT IN ('queued','running') ORDER BY rowid DESC LIMIT 8")]
    return {"enabled":enabled(),"configured":store.setting("crawler_enabled",False),"online":config.ONLINE,"counts":counts,"daily_attempts":row[0] if row else 0,"daily_limit":LIMIT,"recent":recent}
def configure(on):
    if on and not config.BACKGROUND_RESEARCH:raise ValueError("Set AETHER_BACKGROUND_RESEARCH=1 in server configuration first.")
    if on and not config.ONLINE:raise ValueError("Web access is disabled in server configuration")
    store.set_setting("crawler_enabled",bool(on))
    if on:
        for url in DEFAULT_SEEDS:enqueue(url)
    return status()
def claim():
    with store.connect() as c:
        c.execute("BEGIN IMMEDIATE")
        d=day();r=c.execute("SELECT attempted FROM crawl_daily WHERE day=?",(d,)).fetchone()
        if r and r[0]>=LIMIT:return None
        row=c.execute("SELECT url,depth FROM crawl_queue WHERE state='queued' ORDER BY depth,rowid LIMIT 1").fetchone()
        if row:
            c.execute("UPDATE crawl_queue SET state='running',day=? WHERE url=?",(d,row[0]))
            c.execute("INSERT INTO crawl_daily VALUES (?,1) ON CONFLICT(day) DO UPDATE SET attempted=attempted+1",(d,))
            return tuple(row)
def complete(url,state,detail):
    with store.connect() as c:c.execute("UPDATE crawl_queue SET state=?,detail=? WHERE url=?",(state,detail[:160],url))
def process(url,depth,stop):
    host=urllib.parse.urlsplit(url).netloc
    r=rules(url)
    if not r.can_fetch(AGENT,url):return "skipped","robots.txt disallows access"
    delay=max(3,r.crawl_delay(AGENT) or 0,r.crawl_delay("*") or 0)
    rate=r.request_rate(AGENT) or r.request_rate("*")
    if rate and rate.requests>0:delay=max(delay,rate.seconds/rate.requests)
    if delay>60:return "skipped","Site requests a crawl delay over 60 seconds"
    wait=max(0,delay-(time.monotonic()-LAST.get(host,0)))
    if stop.wait(wait) or not enabled():return "queued","Paused"
    LAST[host]=time.monotonic()
    code,headers,body=fetch(url)
    if code!=200:return "skipped","HTTP "+str(code)+" (redirects and access restrictions not followed)"
    if not headers.get("content-type","").startswith("text/html"):return "skipped","Not HTML"
    page=Page();page.feed(body.decode("utf-8","replace"))
    robots=headers.get("x-robots-tag","").lower()
    if "noindex" in robots or "none" in robots or page.noindex:return "skipped","Page asks not to be indexed"
    title=" ".join(" ".join(page.title).split())[:200] or host
    text=" ".join(" ".join(page.parts).split())[:1800]
    if len(text)<80:return "skipped","Insufficient readable text"
    # Store bounded text as untrusted evidence, never execute page content.
    store.add([{"url":url,"title":title,"body":text,"publisher":"Public web · "+host}],"public web crawl")
    if depth<3 and not page.nofollow and "nofollow" not in robots:
        for link in page.links[:20]:
            try:enqueue(urllib.parse.urljoin(url,link),depth+1)
            except (ValueError,UnicodeError):pass
    return "learned","Indexed a short excerpt; accuracy not independently verified"
def worker(stop):
    with store.connect() as c:c.execute("UPDATE crawl_queue SET state='queued' WHERE state='running'")
    while not stop.wait(5):
        if not enabled():continue
        if not LOCK.acquire(blocking=False):continue
        try:
            item=claim()
            if not item:continue
            url,depth=item
            try:state,detail=process(url,depth,stop)
            except Exception as e:state,detail="failed",type(e).__name__
            complete(url,state,detail)
        finally:LOCK.release()
