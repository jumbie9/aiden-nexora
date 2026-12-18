"""Private, authenticated image storage. Only decoded still images are stored."""
import io,json,os,re,shutil,time,uuid,warnings,threading
from datetime import datetime,timezone
from PIL import Image,ImageOps
from . import config

MAX_UPLOAD=20*1024*1024
MAX_PIXELS=16_000_000
MIN_FREE=1024**3
ID=re.compile(r"[a-f0-9]{32}")
START=time.monotonic()
LOCK=threading.RLock()

def files():
    return [p for p in config.IMAGES.glob("*.png") if ID.fullmatch(p.stem) and not p.is_symlink() and p.is_file()]

def host():
    return {"free_bytes":shutil.disk_usage(config.DATA).free,"images":len(files()),"uptime_seconds":int(time.monotonic()-START)}

def page(offset,limit):
    paths=sorted(files(),key=lambda p:p.stat().st_mtime,reverse=True)
    items=[]
    for p in paths[offset:offset+limit]:
        info={"id":p.stem,"url":"/api/images/"+p.name,"prompt":"Stored image","created":datetime.fromtimestamp(p.stat().st_mtime,timezone.utc).isoformat(),"model":"local"}
        try:
            data=json.loads(p.with_suffix(".json").read_text(encoding="utf-8"))
            for k in ("prompt","created","model","width","height","provider"):
                if k in data:info[k]=data[k]
        except (OSError,ValueError,TypeError):pass
        items.append(info)
    return {"items":items,"total":len(paths),"offset":offset,"limit":limit}

def save(raw,name):
    with LOCK:return _save(raw,name)

def _save(raw,name):
    if not raw or len(raw)>MAX_UPLOAD:raise ValueError("Upload one image up to 20 MiB.")
    if shutil.disk_usage(config.DATA).free<MIN_FREE+MAX_PIXELS*4:raise ValueError("Storage is nearly full. Free disk space before uploading.")
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("error",Image.DecompressionBombWarning)
            with Image.open(io.BytesIO(raw)) as im:
                if im.format not in {"PNG","JPEG","WEBP"} or getattr(im,"n_frames",1)!=1 or im.width*im.height>MAX_PIXELS or max(im.size)>8192:
                    raise ValueError("Use a still PNG, JPEG or WebP of at most 16 megapixels and 8192 pixels per side.")
                im.load()
                image=ImageOps.exif_transpose(im).convert("RGBA" if "A" in im.getbands() else "RGB")
                # Reconstruct pixels without EXIF or other embedded metadata.
                image.info.clear()
    except (OSError,Image.DecompressionBombError,Image.DecompressionBombWarning):
        raise ValueError("Invalid or oversized image. Choose a still PNG, JPEG or WebP.") from None
    ident=uuid.uuid4().hex; p=config.IMAGES/(ident+".png");tmp=p.with_suffix(".upload")
    name=re.split(r"[/\\]",name)[-1][:200] or "Uploaded image"
    meta={"id":ident,"url":"/api/images/"+p.name,"prompt":name,"created":datetime.now(timezone.utc).isoformat(),"model":"upload","width":image.width,"height":image.height}
    try:
        image.save(tmp,format="PNG");tmp.replace(p)
        tmp.write_text(json.dumps(meta,ensure_ascii=False),encoding="utf-8");tmp.replace(p.with_suffix(".json"))
    except Exception:
        tmp.unlink(missing_ok=True);p.unlink(missing_ok=True);raise
    return meta
