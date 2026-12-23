"""Explicitly opt-in OpenRouter image generation, separate from local/private studio."""
import asyncio,base64,binascii,io,json,os,re,time,uuid
from datetime import datetime,timezone
import httpx
from PIL import Image,UnidentifiedImageError
from . import config,store,independent_engine

ENDPOINT="https://openrouter.ai/api/v1/images"
MAX_RESPONSE=24*1024*1024
MAX_IMAGE=16*1024*1024
CF_MODEL="@cf/black-forest-labs/flux-1-schnell"
def provider():return os.getenv("NEXORA_IMAGE_PROVIDER","local").strip().lower()
def model():return independent_engine.image_model() if provider()=="independent" else os.getenv("NEXORA_IMAGE_MODEL","").strip() or (CF_MODEL if provider()=="cloudflare" else "")
def configured():
    return provider()=="independent" or (config.AI_POLICY!="independent" and provider() in {"openrouter","cloudflare"})
def available():
    if not configured():return False
    if provider()=="independent":return independent_engine.configured()
    if provider()=="cloudflare":
        return model()==CF_MODEL and bool(re.fullmatch(r"[a-fA-F0-9]{32}",os.getenv("CLOUDFLARE_ACCOUNT_ID","").strip())) and bool(os.getenv("CLOUDFLARE_API_TOKEN","").strip())
    return provider()=="openrouter" and bool(model()) and bool(os.getenv("OPENROUTER_API_KEY","").strip())
def setup_message():
    if config.AI_POLICY=="independent" and provider()!="independent":return "Third-party image inference is disabled. Configure AETHER_IMAGE_PROVIDER=independent or run the local image worker."
    if provider()=="independent":return "Configure your self-hosted AETHER_ENGINE_URL and AETHER_ENGINE_KEY, and install the image model on that host."
    if provider()=="cloudflare":return "Set CLOUDFLARE_ACCOUNT_ID, CLOUDFLARE_API_TOKEN and AETHER_IMAGE_MODEL="+CF_MODEL+"."
    return "Configure AETHER_IMAGE_PROVIDER=cloudflare or openrouter, AETHER_IMAGE_MODEL and the corresponding credentials."
async def cloudflare_request(prompt):
    if not available():raise RuntimeError(setup_message())
    account=os.environ["CLOUDFLARE_ACCOUNT_ID"].strip()
    key=os.environ["CLOUDFLARE_API_TOKEN"].strip()
    url="https://api.cloudflare.com/client/v4/accounts/"+account+"/ai/run/"+CF_MODEL
    try:
        async with httpx.AsyncClient(timeout=httpx.Timeout(120,connect=8),follow_redirects=False) as client:
            async with client.stream("POST",url,headers={"Authorization":"Bearer "+key,"Content-Type":"application/json"},json={"prompt":prompt,"steps":4}) as r:
                if not r.is_success:
                    raise RuntimeError({401:"Cloudflare token rejected.",403:"Cloudflare denied this request. Check Workers AI permissions, account and plan.",402:"Cloudflare quota or billing restriction reached.",429:"Cloudflare daily allowance or rate limit reached. Try later."}.get(r.status_code,f"Cloudflare image API returned HTTP {r.status_code}."))
                body=bytearray()
                async for chunk in r.aiter_bytes():
                    body.extend(chunk)
                    if len(body)>MAX_RESPONSE:raise RuntimeError("Image response exceeds the safe size limit.")
                if r.headers.get("content-type","").split(";")[0] in {"image/png","image/jpeg","image/webp"}:
                    return {"data":[{"b64_json":base64.b64encode(body).decode()}]}
        data=json.loads(body)
        if data.get("success") is False:raise RuntimeError("Cloudflare refused image generation. Check Workers AI quota, token permissions and account activity.")
        return {"data":[{"b64_json":data["result"]["image"]}]}
    except httpx.TimeoutException:raise RuntimeError("Cloudflare image request timed out; check account activity before retrying.") from None
    except httpx.HTTPError:raise RuntimeError("Could not connect to Cloudflare Workers AI.") from None
    except (ValueError,TypeError,KeyError,AttributeError):raise RuntimeError("Cloudflare returned an invalid image response.") from None
async def request(prompt):
    if not available():raise RuntimeError(setup_message())
    if provider()=="independent":return await independent_engine.images(prompt)
    if provider()=="cloudflare":return await cloudflare_request(prompt)
    key=os.getenv("OPENROUTER_API_KEY","").strip()
    if not key or not model():raise RuntimeError("Set OPENROUTER_API_KEY and AETHER_IMAGE_MODEL in Render.")
    if not re.fullmatch(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.:-]+",model()):raise RuntimeError("Choose an exact OpenRouter image model ID.")
    try:
        async with httpx.AsyncClient(timeout=httpx.Timeout(120,connect=8),follow_redirects=False) as client:
            async with client.stream("POST",ENDPOINT,headers={"Authorization":"Bearer "+key,"Content-Type":"application/json"},json={"model":model(),"prompt":prompt,"n":1}) as r:
                if not r.is_success:
                    raise RuntimeError({401:"OpenRouter image API key rejected.",402:"OpenRouter image credits are insufficient or the key spending limit was reached.",403:"OpenRouter refused this image request.",404:"OpenRouter image model unavailable. Check AETHER_IMAGE_MODEL.",429:"OpenRouter image provider is rate limited. Try later."}.get(r.status_code,f"OpenRouter image API returned HTTP {r.status_code}."))
                body=bytearray()
                async for chunk in r.aiter_bytes():
                    body.extend(chunk)
                    if len(body)>MAX_RESPONSE:raise RuntimeError("Image response exceeds the safe size limit.")
        return json.loads(body)
    except httpx.TimeoutException:raise RuntimeError("Cloud image request timed out. Check the configured image provider activity before retrying.") from None
    except httpx.HTTPError:raise RuntimeError("Could not connect to OpenRouter image API.") from None
    except (ValueError,TypeError):raise RuntimeError("OpenRouter returned an invalid image response.") from None
def generate(prompt):
    if not available():raise RuntimeError(setup_message())
    if not prompt.strip() or len(prompt)>2000:raise RuntimeError("Enter an image prompt of 1–2000 characters.")
    try:payload=asyncio.run(asyncio.wait_for(request(prompt),timeout=610 if provider()=="independent" else 145))
    except TimeoutError:raise RuntimeError("Cloud image request exceeded its time limit. Check the configured image provider activity before retrying.") from None
    try:
        item=payload["data"][0];encoded=item["b64_json"]
        if not isinstance(encoded,str) or len(encoded)>MAX_RESPONSE:raise ValueError()
        raw=base64.b64decode(encoded,validate=True)
        if not raw or len(raw)>MAX_IMAGE:raise ValueError()
        with Image.open(io.BytesIO(raw)) as im:
            if im.width*im.height>16_000_000 or im.width>4096 or im.height>4096:raise ValueError()
            if im.format not in {"PNG","JPEG","WEBP"}:raise ValueError()
            im.load();png=im.convert("RGBA" if "A" in im.getbands() else "RGB");width,height=png.size
    except (KeyError,IndexError,TypeError,ValueError,binascii.Error,OSError,Image.DecompressionBombError):raise RuntimeError("The image provider did not return a supported image. Check model and provider availability.") from None
    ident=uuid.uuid4().hex;dest=config.IMAGES/(ident+".png");tmp=dest.with_suffix(".tmp")
    meta={"id":ident,"prompt":prompt,"model":model(),"created":datetime.now(timezone.utc).isoformat(),"url":"/api/images/"+dest.name,"width":width,"height":height,"provider":provider()}
    if provider()=="independent":
        for key,maximum in (("seed",4294967295),("steps",40)):
            value=item.get(key)
            if type(value) is int and 0<=value<=maximum:meta[key]=value
    try:
        png.save(tmp,format="PNG");tmp.replace(dest)
        tmp.write_text(json.dumps(meta,ensure_ascii=False),encoding="utf-8");tmp.replace(dest.with_suffix(".json"))
    except Exception:
        tmp.unlink(missing_ok=True);dest.unlink(missing_ok=True);raise
    store.log("image","Image generated via configured "+provider()+" model")
    return meta
