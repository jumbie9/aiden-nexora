"""Dependency-light CPU inference for the same learned Vision Mini model weights.
The browser and Python implementations read the same same-origin, SHA-256-checked asset catalog.
"""
from array import array
from functools import lru_cache
from pathlib import Path
import hashlib,io,json,math,re,secrets,sys
from PIL import Image
from . import config

SUBJECTS=("tree","forest","mountains","sunset")
TIMES=("day","dusk","night")
W,H=96,64
DIMS=(9,96,96,32)
PIXELS=W*H*3
COUNTS=(9*96,96,96*96,96,96*32,32,PIXELS,32*PIXELS)
SIZE=sum(COUNTS)*2
MASK=0xffffffff

def parse(prompt):
    q=re.sub(r"\s+"," ",prompt.strip().lower().rstrip(".!?"))
    m=re.fullmatch(r"(?:(?:a|an|the|some) )?(?:(simple|beautiful|pine) )?(tree|forest|trees|mountain|mountains|sunset)(?: (?:at|in|during) (?:the )?(day|daylight|morning|dusk|sunset|night))?",q)
    if not m or (m[1]=="pine" and m[2] not in ("forest","trees")):return None
    subject={"trees":"forest","mountain":"mountains"}.get(m[2],m[2])
    time="night" if m[3]=="night" else "dusk" if m[3] in ("dusk","sunset") or (not m[3] and subject=="sunset") else "day"
    return subject,time

def catalog():
    m=json.loads((config.ROOT/"static"/"vision-mini-v1.json").read_text(encoding="utf8"))
    if m.get("schema")!=1 or m.get("id")!="aiden-vision-mini-v1" or m.get("width")!=W or m.get("height")!=H or m.get("encoding")!="int16-le-per-tensor-scale" or len(m.get("models",[]))!=4:
        raise ValueError("Invalid Vision Mini catalog")
    seen=set()
    for r in m["models"]:
        subject=r.get("subject")
        if subject not in SUBJECTS or subject in seen or r.get("id")!=f"aiden-vision-{subject}-v1" or r.get("weight_file")!=f"vision-mini-{subject}-v1.i16" or r.get("bytes")!=SIZE or tuple(r.get("dims",()))!=DIMS or not re.fullmatch(r"[a-f0-9]{64}",r.get("sha256","")):
            raise ValueError("Invalid Vision Mini model entry")
        scales=r.get("scales",[])
        if len(scales)!=8 or any(type(x) not in (int,float) or not math.isfinite(x) or not 0<x<=1 for x in scales):
            raise ValueError("Invalid Vision Mini model scales")
        seen.add(subject)
    return m

def available():
    try:
        return all((config.ROOT/"static"/v["weight_file"]).stat().st_size==v["bytes"] for v in catalog()["models"])
    except (OSError,ValueError,TypeError,KeyError):return False

@lru_cache(maxsize=2)
def _load(root,subject,expected,scales):
    path=Path(root)/f"vision-mini-{subject}-v1.i16"
    if path.stat().st_size!=SIZE:raise ValueError("Vision Mini model size mismatch")
    raw=path.read_bytes()
    if hashlib.sha256(raw).hexdigest()!=expected:raise ValueError("Vision Mini model integrity check failed")
    q=array("h");q.frombytes(raw)
    if sys.byteorder!="little":q.byteswap()
    tensors=[];off=0
    for size,scale in zip(COUNTS,scales):
        tensors.append(array("f",(n*scale for n in q[off:off+size])))
        off+=size
    return tensors

def features(time,seed):
    n=seed&MASK;x=[float(time==t) for t in TIMES]
    for _ in range(6):
        n=(n+0x6D2B79F5)&MASK;t=n
        t=((t^(t>>15))*(t|1))&MASK
        t=(t^((t+(((t^(t>>7))*(t|61))&MASK))&MASK))&MASK
        x.append(2*((t^(t>>14))&MASK)/4294967296-1)
    return x

def dense(x,w,b,output,relu=False):
    out=list(b)
    for i,v in enumerate(x):
        start=i*output
        for j in range(output):out[j]+=v*w[start+j]
    return [max(0.0,y) for y in out] if relu else out

def generate(prompt,seed=None):
    spec=parse(prompt)
    if not spec:raise ValueError("Vision Mini supports tree, forest, mountains or sunset, optionally day, dusk or night.")
    subject,time=spec
    if seed is None:seed=secrets.randbits(32)
    if type(seed) is not int or not 0<=seed<=MASK:raise ValueError("Invalid Vision Mini seed.")
    r=next(r for r in catalog()["models"] if r["subject"]==subject)
    t=_load(str(config.ROOT/"static"),subject,r["sha256"],tuple(r["scales"]))
    x=features(time,seed)
    for j in range(3):x=dense(x,t[2*j],t[2*j+1],DIMS[j+1],j<2)
    rgb=dense(x,t[7],t[6],PIXELS)
    pixels=bytes(min(255,max(0,round(v*255))) for v in rgb)
    img=Image.frombytes("RGB",(W,H),pixels).resize((W*8,H*8),Image.Resampling.BICUBIC)
    stream=io.BytesIO();img.save(stream,format="PNG")
    return {"png":stream.getvalue(),"seed":seed,"model":r["id"],"width":W*8,"height":H*8}
