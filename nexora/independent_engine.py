"""Owner-configured OpenAI-compatible endpoint; no request-derived destinations."""
import asyncio,json,os,re
from urllib.parse import urlsplit
import httpx
from . import config

def endpoint():
    raw=os.getenv("NEXORA_ENGINE_URL","").strip()
    if not raw and not config.CLOUD:raw="http://127.0.0.1:8080/v1"
    if not raw:raise ValueError("Set AETHER_ENGINE_URL to your self-hosted AI API ending in /v1.")
    try:
        u=urlsplit(raw);port=u.port
        loopback=u.hostname in {"127.0.0.1","::1","localhost"}
        if not u.hostname or u.username or u.password or u.query or u.fragment or u.path.rstrip("/")!="/v1":raise ValueError()
        if u.scheme!="https" and not(u.scheme=="http" and loopback):raise ValueError()
        key=os.getenv("NEXORA_ENGINE_KEY","").strip()
        if not loopback and len(key)<24:raise ValueError()
        if key and (len(key)>512 or any(ord(c)<33 or ord(c)>126 for c in key)):raise ValueError()
    except (ValueError,UnicodeError):
        raise ValueError("Independent engine requires a /v1 URL, HTTPS and an owner-controlled key for non-loopback hosts. No credentials or query in the URL.") from None
    return raw.rstrip("/"),key

def model():return (os.getenv("NEXORA_ENGINE_MODEL","").strip() or (config.MODEL if config.PROVIDER=="independent" else "aiden-local"))
def image_model():return os.getenv("NEXORA_ENGINE_IMAGE_MODEL","turbo").strip() or "turbo"
def configured():
    try:
        endpoint();return bool(model()) and len(model())<=200 and bool(re.fullmatch(r"[A-Za-z0-9_.:/-]+",model()))
    except ValueError:return False

async def request(path,payload=None,*,limit=2*1024*1024,timeout=180):
    if path not in {"models","chat/completions","images/generations"}:raise ValueError("Unknown engine route.")
    base,key=endpoint();headers={"Authorization":"Bearer "+key} if key else {}
    try:
        async with httpx.AsyncClient(timeout=httpx.Timeout(timeout,connect=8),follow_redirects=False,trust_env=False) as client:
            async with client.stream("GET" if payload is None else "POST",base+"/"+path,headers=headers,**({} if payload is None else {"json":payload})) as r:
                if not r.is_success:raise RuntimeError("Independent engine returned HTTP "+str(r.status_code)+". Check your engine, model and credentials. No fallback.")
                body=bytearray()
                async for chunk in r.aiter_bytes():
                    body.extend(chunk)
                    if len(body)>limit:raise RuntimeError("Independent engine response is too large.")
        data=json.loads(body)
        if not isinstance(data,dict):raise ValueError()
        return data
    except httpx.TimeoutException:raise RuntimeError("Independent engine timed out. Check your host and model.") from None
    except httpx.HTTPError:raise RuntimeError("Cannot reach the independent engine. Start your own API and verify its address.") from None
    except (ValueError,TypeError):raise RuntimeError("Independent engine returned invalid data.") from None

def chat(messages,chosen_model):
    try:
        data=asyncio.run(asyncio.wait_for(request("chat/completions",{"model":chosen_model,"messages":messages,"stream":False,"max_tokens":512}),timeout=190))
        answer=data["choices"][0]["message"]["content"]
        if not isinstance(answer,str) or not answer.strip():raise ValueError()
        return answer.strip()
    except TimeoutError:raise RuntimeError("Independent engine timed out. No fallback.") from None
    except (ValueError,KeyError,IndexError,TypeError):raise RuntimeError("Independent engine returned no usable chat response.") from None

async def images(prompt):
    return await request("images/generations",{"model":image_model(),"prompt":prompt,"n":1,"size":"512x512","response_format":"b64_json"},limit=24*1024*1024,timeout=600)

def probe():
    """No generation, model download, or provider fallback. Do not expose URLs or secrets."""
    if not configured():return {"configured":False,"reachable":False,"models":[],"message":"Configure a trusted independent engine endpoint."}
    try:
        data=asyncio.run(asyncio.wait_for(request("models",timeout=12),timeout=16))
        ids=[v["id"][:200] for v in data.get("data",[])[:40] if isinstance(v,dict) and isinstance(v.get("id"),str)]
        return {"configured":True,"reachable":True,"models":ids,"selected_available":model() in ids,"message":"Model catalog retrieved; inference not yet verified."}
    except (RuntimeError,ValueError,TimeoutError,TypeError):
        return {"configured":True,"reachable":False,"models":[],"message":"Cannot retrieve model catalog. Check your API host, key and network."}
