"""Explicit, bounded requests to fixed public data providers. No arbitrary URLs or external actions."""
import os,re,json
from datetime import datetime, timezone
from decimal import Decimal,InvalidOperation
from email.utils import parsedate_to_datetime
from urllib.parse import urlsplit
import xml.etree.ElementTree as ET
from . import research,config,store,preferences
class ToolError(ValueError):pass
NEWS="https://feeds.bbci.co.uk/news/rss.xml"
QUOTE="https://www.alphavantage.co/query"
def allowed():
    return config.ONLINE and not store.setting("paused",False)
def quote_configured():return bool(os.getenv("ALPHA_VANTAGE_API_KEY","").strip())
def require_online():
    if not allowed():raise ToolError("Public internet tools are disabled or paused. Enable web access and resume research in Admin Lab.")
def headlines():
    require_online()
    try:
        raw=research.get(NEWS)
        if b"<!DOCTYPE" in raw.upper() or b"<!ENTITY" in raw.upper():raise ValueError()
        root=ET.fromstring(raw);items=[]
        for item in root.findall("./channel/item"):
            title=research.clean(item.findtext("title",""))[:250]
            link=item.findtext("link","").strip()
            u=urlsplit(link)
            if u.scheme!="https" or u.hostname not in {"www.bbc.com","www.bbc.co.uk","bbc.com","bbc.co.uk"} or u.username or u.password or not title:continue
            published=item.findtext("pubDate","")
            try:published=parsedate_to_datetime(published).isoformat()
            except (ValueError,TypeError,OverflowError):published="Publication time not reported"
            items.append({"title":title,"url":link,"publisher":"BBC News","origin":"live feed","published":published})
            if len(items)>=5:break
        if not items:raise ValueError()
        return items
    except Exception:raise ToolError("The BBC headline feed is unavailable or returned no usable items. No current headlines were invented.") from None
def quote(symbol):
    require_online()
    if not re.fullmatch(r"[A-Z][A-Z0-9.-]{0,11}",symbol):raise ToolError("Enter a valid ticker, e.g. AAPL.")
    key=os.getenv("ALPHA_VANTAGE_API_KEY","").strip()
    if not key:raise ToolError("Stock quotes require ALPHA_VANTAGE_API_KEY in the server environment. No quote was requested.")
    try:
        feed=preferences.get()["quote_feed"]
        params={"function":"GLOBAL_QUOTE","symbol":symbol,"apikey":key}
        if feed!="latest":params["entitlement"]=feed
        data=json.loads(research.get(QUOTE,params))
        q=data["Global Quote"]
        if q["01. symbol"].upper()!=symbol:raise ValueError()
        raw_price=q["05. price"];day=q["07. latest trading day"]
        if not isinstance(raw_price,str) or not re.fullmatch(r"[0-9]{1,13}(?:\.[0-9]{1,12})?",raw_price):raise ValueError()
        price=Decimal(raw_price)
        datetime.strptime(day,"%Y-%m-%d")
        if not price.is_finite() or price<=0 or price>Decimal("1e12"):raise ValueError()
        return {"symbol":symbol,"price":format(price,"f"),"date":day,"requested_feed":feed,"retrieved_at":datetime.now(timezone.utc).isoformat(timespec="seconds")}
    except Exception:raise ToolError("Quote unavailable for the selected market-data feed. Check ticker, API key, quota or subscription entitlement; change the feed in Settings if desired. No price or automatic downgrade was used.") from None

def web_search_configured():
    return bool(os.getenv("BRAVE_SEARCH_API_KEY","").strip()) and os.getenv("NEXORA_BRAVE_SEARCH","0")=="1"

def web_search(query):
    """Optional metered search; only called in response to explicit chat research."""
    require_online()
    if not web_search_configured():return []
    import httpx
    key=os.getenv("BRAVE_SEARCH_API_KEY","").strip()
    try:
        with httpx.Client(timeout=httpx.Timeout(6,connect=3),follow_redirects=False) as c:
            with c.stream("GET","https://api.search.brave.com/res/v1/web/search",params={"q":query[:400],"count":5},headers={"X-Subscription-Token":key,"Accept":"application/json"}) as r:
                r.raise_for_status();raw=bytearray()
                for chunk in r.iter_bytes():
                    raw.extend(chunk)
                    if len(raw)>1_000_000:raise ValueError()
        items=[]
        from . import crawler
        for x in json.loads(raw).get("web",{}).get("results",[])[:5]:
            try:url=crawler.canonical(x["url"])
            except (KeyError,ValueError,TypeError):continue
            title=research.clean(x.get("title",""));body=research.clean(x.get("description",""))
            if title and body:items.append({"url":url,"title":title,"body":body,"publisher":"Public web · "+urlsplit(url).hostname})
        return items
    except Exception:raise ToolError("Optional web search provider unavailable. Check configuration and quota.") from None
