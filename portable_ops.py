"""Portable-drive maintenance: local process locks, integrity checks, and safe backup copies."""
import hashlib,json,os,re,shutil,sqlite3,stat,time,zipfile,tempfile
from pathlib import Path,PurePosixPath
from contextlib import contextmanager
from datetime import datetime,timezone

CACHES={"native_models","image_models","hf_cache"}
CHUNK=1024*1024

@contextmanager
def session_lock(path):
    """Advisory lock for cooperating processes, released by the OS on process exit."""
    path=Path(path);path.parent.mkdir(parents=True,exist_ok=True)
    with path.open("a+b") as f:
        if f.seek(0,2)==0:f.write(b"0");f.flush()
        f.seek(0)
        try:
            if os.name=="nt":
                import msvcrt
                msvcrt.locking(f.fileno(),msvcrt.LK_NBLCK,1)
            else:
                import fcntl
                fcntl.flock(f.fileno(),fcntl.LOCK_EX|fcntl.LOCK_NB)
        except OSError as e:raise RuntimeError("Aiden is already running, installing, or backing up on this drive. Stop it before continuing.") from e
        try:yield
        finally:
            f.seek(0)
            if os.name=="nt":msvcrt.locking(f.fileno(),msvcrt.LK_UNLCK,1)
            else:fcntl.flock(f.fileno(),fcntl.LOCK_UN)

def hash_file(p):
    h=hashlib.sha256()
    with Path(p).open("rb") as f:
        while chunk:=f.read(CHUNK):h.update(chunk)
    return h.hexdigest()

def model_files(path,deep=False):
    """Validate expected model files, all indexed shards, and recorded hashes when available."""
    path=Path(path)
    if path.is_symlink() or not (path/".ready").is_file():return False,"Ready marker missing"
    try:
        required=["config.json","tokenizer.json","tokenizer_config.json"]
        for name in required:
            p=path/name
            if not p.is_file() or p.is_symlink() or p.stat().st_size==0:return False,"Missing "+name
            if deep or name!="tokenizer.json":json.loads(p.read_text(encoding="utf-8"))
        index=path/"model.safetensors.index.json"
        if index.is_file():
            mapping=json.loads(index.read_text(encoding="utf-8"))["weight_map"]
            names=set(mapping.values())
        else:names={p.name for p in path.glob("*.safetensors")}
        if not names:return False,"No model weights found"
        for name in names:
            if not isinstance(name,str) or Path(name).name!=name or not name.endswith(".safetensors"):return False,"Invalid shard index"
            p=path/name
            if not p.is_file() or p.is_symlink() or p.stat().st_size<8:return False,"Missing or incomplete "+name
        if (path/".integrity.json").is_file() or deep:
            m=path/".integrity.json"
            if not m.is_file():return True,"Files present; no stored hash manifest (legacy download)"
            files=json.loads(m.read_text(encoding="utf-8"))
            if not isinstance(files,dict) or not all(n in files for n in required+list(names)):return False,"Incomplete integrity manifest"
            for name,info in files.items():
                if Path(name).name!=name:return False,"Invalid integrity manifest"
                p=path/name
                if not p.is_file() or p.is_symlink() or p.stat().st_size!=info["size"] or (deep and hash_file(p)!=info["sha256"]):return False,"Hash or size mismatch: "+name
            return True,"Manifest verified" if deep else "File sizes match manifest"
        return True,"Required files present"
    except (OSError,ValueError,KeyError,TypeError) as e:return False,"Invalid model metadata: "+type(e).__name__

def write_model_manifest(path):
    path=Path(path)
    files={}
    for p in sorted(path.iterdir()):
        if p.is_file() and not p.is_symlink() and not p.name.startswith("."):
            files[p.name]={"size":p.stat().st_size,"sha256":hash_file(p)}
    tmp=path/".integrity.tmp";tmp.write_text(json.dumps(files,indent=2),encoding="utf-8");tmp.replace(path/".integrity.json")

def backup_files(data,include_models):
    root=Path(data).resolve()
    for p in sorted(root.rglob("*")):
        rel=p.relative_to(root)
        if rel.parts[0] in {"hf_cache","engine_api_key.txt"} or (not include_models and rel.parts[0] in CACHES):continue
        if p.is_symlink():raise ValueError("Backup refuses symbolic links: "+str(rel))
        if p.is_file() and not p.name.endswith(("-wal","-shm","-journal")):yield p,rel.as_posix()

def create_backup(data,dest,include_models=False):
    data=Path(data).resolve();dest=Path(dest).resolve()
    if not data.is_dir():raise ValueError("No Aiden data directory found.")
    if dest.exists():raise ValueError("Backup destination already exists.")
    if dest.is_relative_to(data):raise ValueError("Keep backup outside the data directory.")
    dest.parent.mkdir(parents=True,exist_ok=True)
    manifest={};tmp=dest.with_name(dest.name+".partial")
    if tmp.exists():raise ValueError("Partial backup already exists; inspect or remove it first.")
    # Stable SQLite copy, even if a legacy process left an uncheckpointed WAL.
    with tempfile.TemporaryDirectory(dir=dest.parent) as t:
        try:
            with zipfile.ZipFile(tmp,"x",compression=zipfile.ZIP_DEFLATED,allowZip64=True) as z:
                for p,rel in backup_files(data,include_models):
                    if p.suffix in {".sqlite3",".db",".sqlite"}:
                        copy=Path(t)/"dbcopy.sqlite3";copy.unlink(missing_ok=True)
                        src=sqlite3.connect(p.as_uri()+"?mode=ro",uri=True,timeout=5);out=sqlite3.connect(copy)
                        try:src.backup(out)
                        finally:out.close();src.close()
                        p=copy
                    h=hashlib.sha256();size=0
                    with p.open("rb") as f,z.open("data/"+rel,"w",force_zip64=True) as target:
                        while chunk:=f.read(CHUNK):target.write(chunk);h.update(chunk);size+=len(chunk)
                    manifest["data/"+rel]={"size":size,"sha256":h.hexdigest()}
                z.writestr("manifest.json",json.dumps({"format":"aiden-backup-1","created":datetime.now(timezone.utc).isoformat(),"included_models":include_models,"files":manifest},indent=2))
            tmp.replace(dest)
        except BaseException:
            tmp.unlink(missing_ok=True);raise
    return len(manifest)

def safe_relative(name):
    p=PurePosixPath(name)
    if not name.startswith("data/") or "\\" in name or ":" in name or len(p.parts)<2 or any(x in {"..",".",""} or x.rstrip(" .")!=x for x in name.split("/")) or any(re.fullmatch(r"(?i)(CON|PRN|AUX|NUL|COM[1-9]|LPT[1-9])(?:\..*)?",x) for x in p.parts):raise ValueError("Unsafe backup path")
    return Path(*p.parts[1:])

def restore_backup(source,destination):
    """Extract only verified entries to a NEW directory. Never replace existing data."""
    dest=Path(destination).resolve()
    if dest.exists():raise ValueError("Restore destination must be a new folder.")
    dest.parent.mkdir(parents=True,exist_ok=True)
    tmp=dest.with_name(dest.name+".restoring")
    if tmp.exists():raise ValueError("Partial restore exists; inspect it before retrying.")
    with zipfile.ZipFile(source) as z:
        infos=z.infolist()
        if len(infos)>200000 or sum(n.filename=="manifest.json" for n in infos)!=1:raise ValueError("Invalid backup index.")
        m=z.getinfo("manifest.json")
        if m.file_size>64*1024*1024:raise ValueError("Backup manifest exceeds limit.")
        manifest=json.loads(z.read(m))
        if manifest.get("format")!="aiden-backup-1" or not isinstance(manifest.get("files"),dict):raise ValueError("Unsupported backup format.")
        entries=manifest["files"];actual={x.filename for x in infos if x.filename!="manifest.json"}
        if actual!=set(entries) or len(infos)!=len(entries)+1:raise ValueError("Missing or duplicate entries.")
        seen=set();total=0;plans=[]
        for n,meta in entries.items():
            rel=safe_relative(n);key=str(rel).casefold()
            if key in seen:raise ValueError("Conflicting file names.")
            seen.add(key);info=z.getinfo(n)
            if stat.S_ISLNK(info.external_attr>>16) or info.is_dir() or info.file_size!=meta["size"] or not re.fullmatch(r"[a-f0-9]{64}",meta["sha256"]):raise ValueError("Invalid archive member.")
            total+=info.file_size;plans.append((info,meta,rel))
        if total>shutil.disk_usage(dest.parent).free:raise ValueError("Not enough free space for restore.")
        tmp.mkdir()
        try:
            for info,meta,rel in plans:
                p=tmp/rel;p.parent.mkdir(parents=True,exist_ok=True);h=hashlib.sha256();size=0
                with z.open(info) as f,p.open("xb") as out:
                    while chunk:=f.read(CHUNK):
                        size+=len(chunk)
                        if size>meta["size"]:raise ValueError("Member exceeds declared size.")
                        h.update(chunk);out.write(chunk)
                if size!=meta["size"] or h.hexdigest()!=meta["sha256"]:raise ValueError("Backup hash mismatch: "+info.filename)
            tmp.replace(dest)
        except BaseException:shutil.rmtree(tmp,ignore_errors=True);raise
    return len(entries)
