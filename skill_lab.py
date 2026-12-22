"""Curated skill tests and separately imported local-only evaluation items."""
import hashlib,json,re
from functools import lru_cache
from pathlib import Path
from . import config,languages
@lru_cache(maxsize=1)
def fixed():
    rows=[]
    for k,x in languages.starters().items():
        r=[k,x["question"],x["answers"]]
        rows.append((ident(r),k,"reasoning" if k.startswith("code:") else "translation",r[1],r[2],"curated"))
    for r in json.loads((languages.DATA/"assessment.json").read_text(encoding="utf8")):
        k,q,a=r
        rows.append((ident(r),k,"general" if k=="guard" else "reasoning" if k.startswith("code:") else "translation",q,a,"curated"))
    for r in json.loads((languages.DATA/"skill_tests.json").read_text(encoding="utf8")):
        k,s,q,a=r;rows.append((ident(r),k,s,q,a,"curated"))
    assert len({r[0] for r in rows})==len(rows)
    return tuple(rows)
def ident(r):return hashlib.sha256(json.dumps(r,ensure_ascii=False).encode()).hexdigest()[:20]
@lru_cache(maxsize=2)
def _imported(path,mtime,size):
    data=json.loads(Path(path).read_text(encoding="utf8"))
    if not isinstance(data,dict) or data.get("dataset")!="openlanguagedata/flores_plus" or not re.fullmatch("[a-f0-9]{40}",data.get("revision","")):return ()
    result=[]
    for r in data.get("items",[])[:1200]:
        if not isinstance(r,list) or len(r)!=4:continue
        variety,skill,q,a=r
        if not isinstance(variety,str) or not re.fullmatch(r"[a-z]{3}_[A-Z][a-z]{3}(?:_[a-zA-Z0-9-]{1,32})?",variety):continue
        if skill not in ("parallel_reading","parallel_translation") or not isinstance(q,str) or not 5<len(q)<=4000 or a not in ("A","B","C","D"):continue
        key=variety.split("_")[0]
        result.append((ident([data["revision"],*r]),key,skill,q,[a],"flores+"))
    return tuple({x[0]:x for x in result}.values())
def imported():
    if config.CLOUD:return ()
    p=config.DATA/"benchmarks"/"flores.json"
    try:
        if p.is_symlink() or not p.is_file() or p.stat().st_size>8*1024**2:return ()
        st=p.stat();return _imported(str(p),st.st_mtime_ns,st.st_size)
    except (OSError,ValueError,TypeError):return ()
def rows(include_imported=False):return fixed()+(imported() if include_imported else ())
def summarize(allrows,results):
    coverage={}
    for ident,lang,skill,_,_,source in allrows:
        result=results.get(ident,{}).get("result")
        a=coverage.setdefault(lang,{"total":0,"passed":0,"failed":0,"unavailable":0,"skills":{},"stage":"untested"})
        b=a["skills"].setdefault(skill,{"total":0,"passed":0,"failed":0,"unavailable":0})
        for d in (a,b):
            d["total"]+=1
            if result in ("passed","failed","unavailable"):d[result]+=1
    for a in coverage.values():
        completed=a["passed"]+a["failed"]
        if a["failed"]:a["stage"]="needs practice"
        elif completed==a["total"] and len(a["skills"])>=2:a["stage"]="all available samples passed"
        elif completed:a["stage"]="partially assessed"
        elif a["unavailable"]:a["stage"]="assessment unavailable"
    return coverage
def choose_item(allrows,results,now):
    # Coverage before repetition: spread across languages and competencies, then review weak samples.
    perlang={};perskill={}
    for ident,lang,skill,*_ in allrows:
        if ident in results and results[ident]["result"] in ("passed","failed"):
            perlang[lang]=perlang.get(lang,0)+1
            perskill[(lang,skill)]=perskill.get((lang,skill),0)+1
    eligible=[]
    for r in allrows:
        ident,lang,skill,*_=r;old=results.get(ident)
        if old and now-old["attempted"]<(2592000 if old["result"]=="passed" else 86400):continue
        # In new areas, sample each language before returning for deeper skills.
        priority=(bool(old),perlang.get(lang,0),perskill.get((lang,skill),0),old["attempted"] if old else 0,ident)
        eligible.append((priority,r))
    return min(eligible,key=lambda x:x[0])[1] if eligible else None
