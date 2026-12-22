import sqlite3, re, json, os, tempfile
from contextlib import contextmanager
from datetime import datetime, timezone
from .config import DATA
from .tuning import score
DB = DATA / "nexora.sqlite3"
def now(): return datetime.now(timezone.utc).isoformat(timespec="seconds")
@contextmanager
def connect():
    c = sqlite3.connect(DB, timeout=15)
    c.row_factory = sqlite3.Row
    try:
        with c: yield c
    finally: c.close()
def migrate_legacy_database():
    """Copy the old database into the renamed location, preserving the original."""
    legacy=DB.with_name("synapse.sqlite3")
    if DB.exists() or not legacy.is_file(): return False
    fd,name=tempfile.mkstemp(prefix="nexora-migration-",suffix=".sqlite3",dir=DB.parent)
    os.close(fd)
    try:
        source=sqlite3.connect(legacy.resolve().as_uri()+"?mode=ro",uri=True)
        dest=sqlite3.connect(name)
        try:
            source.backup(dest)
            if dest.execute("PRAGMA integrity_check").fetchone()[0]!="ok": raise RuntimeError("Existing database integrity check failed")
        finally:
            dest.close(); source.close()
        if DB.exists(): raise RuntimeError("New database already exists; migration cancelled")
        os.replace(name,DB)
        return True
    finally:
        if os.path.exists(name): os.unlink(name)
def init():
    migrate_legacy_database()
    with connect() as c:
        c.executescript("""
        PRAGMA journal_mode=WAL;
        CREATE TABLE IF NOT EXISTS chat(id INTEGER PRIMARY KEY, at TEXT, question TEXT, answer TEXT, sources TEXT);
        CREATE TABLE IF NOT EXISTS chat_origins(chat_id INTEGER PRIMARY KEY, origin TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS chat_artifacts(chat_id INTEGER PRIMARY KEY, artifacts TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS knowledge(url TEXT PRIMARY KEY, title TEXT, body TEXT, publisher TEXT, at TEXT, topic TEXT);
        CREATE TABLE IF NOT EXISTS settings(key TEXT PRIMARY KEY, value TEXT);
        CREATE TABLE IF NOT EXISTS activity(id INTEGER PRIMARY KEY, at TEXT, event TEXT, details TEXT);
        CREATE TABLE IF NOT EXISTS source_feedback(chat_id INTEGER, source_id INTEGER, matches INTEGER, length INTEGER, useful INTEGER, at TEXT, PRIMARY KEY(chat_id, source_id));
        """)
    from . import cognition
    cognition.init()
    from . import languages
    languages.init()
    from . import proficiency
    proficiency.init()
    from . import metacognition
    metacognition.init()
    from . import study
    study.init()
    from . import code_lab
    code_lab.init()
def setting(key, default):
    with connect() as c:
        r=c.execute("SELECT value FROM settings WHERE key=?", (key,)).fetchone()
        return json.loads(r[0]) if r else default
def set_setting(key,value):
    with connect() as c: c.execute("INSERT OR REPLACE INTO settings VALUES (?,?)",(key,json.dumps(value)))
def log(event, details=""):
    with connect() as c:
        c.execute("INSERT INTO activity(at,event,details) VALUES (?,?,?)",(now(),event,str(details)[:1000]))
        c.execute("DELETE FROM activity WHERE id NOT IN (SELECT id FROM activity ORDER BY id DESC LIMIT 500)")
def remember(q,a,sources,origin="server"):
    with connect() as c:
        ident=c.execute("INSERT INTO chat(at,question,answer,sources) VALUES (?,?,?,?)",(now(),q,a,json.dumps(sources))).lastrowid
        if origin=="browser":c.execute("INSERT INTO chat_origins(chat_id,origin) VALUES (?,?)",(ident,origin))
        return ident
def history(limit=20):
    with connect() as c:
        rows=c.execute("SELECT chat.*, COALESCE(chat_artifacts.artifacts,'[]') AS artifacts, COALESCE(chat_origins.origin,'server') AS origin FROM chat LEFT JOIN chat_artifacts ON chat.id=chat_artifacts.chat_id LEFT JOIN chat_origins ON chat.id=chat_origins.chat_id ORDER BY chat.id DESC LIMIT ?",(limit,)).fetchall()
    return [dict(r) for r in reversed(rows)]
def words(q): return set(re.findall(r"[a-z0-9]{3,}",q.lower()))-{"the","and","for","with","what","how","about","this","from","that","are","can","does","please"}
def recall(q):
    terms=words(q)
    with connect() as c:
        rows=c.execute("SELECT * FROM chat ORDER BY id DESC LIMIT 1000").fetchall()
    ranked=[(len(terms & words(r["question"]+" "+r["answer"])), dict(r)) for r in rows]
    return [r for n,r in sorted(ranked,key=lambda x:x[0],reverse=True)[:4] if n]
def add(items,topic):
    with connect() as c:
        for x in items:
            c.execute("INSERT OR REPLACE INTO knowledge VALUES (?,?,?,?,?,?)",(x["url"],x["title"],x["body"],x["publisher"],now(),topic))
def rank_features(q,row):
    return len(words(q) & words(row["title"]+" "+row["body"]+" "+row.get("topic",q))),len(row["body"])
def search(q,limit=5):
    terms=words(q)
    with connect() as c:
        rows=c.execute("SELECT * FROM knowledge ORDER BY at DESC LIMIT 3000").fetchall()
    ranked=[]
    for r in rows:
        matches,length=rank_features(q,dict(r))
        if matches: ranked.append((score(matches,length),dict(r)))
    return [r for _,r in sorted(ranked,key=lambda x:x[0],reverse=True)[:limit]]
def status():
    with connect() as c:
        return {"conversations":c.execute("SELECT COUNT(*) FROM chat").fetchone()[0],
                "documents":c.execute("SELECT COUNT(*) FROM knowledge").fetchone()[0],
                "activity":[dict(r) for r in c.execute("SELECT * FROM activity ORDER BY id DESC LIMIT 30")]}
def backup(path):
    with connect() as c:
        dest=sqlite3.connect(path)
        try: c.backup(dest)
        finally: dest.close()

def rate_source(chat_id,source_id,useful):
    with connect() as c:
        row=c.execute("SELECT sources FROM chat WHERE id=?",(chat_id,)).fetchone()
        if not row: raise ValueError("Conversation not found")
        source=next((x for x in json.loads(row[0]) if x.get("id")==source_id),None)
        if not source or "rank_features" not in source: raise ValueError("Source is not available for feedback")
        f=source["rank_features"]
        c.execute("INSERT OR REPLACE INTO source_feedback VALUES (?,?,?,?,?,?)",(chat_id,source_id,f["matches"],f["length"],int(useful),now()))
def feedback_rows():
    with connect() as c: return [dict(r) for r in c.execute("SELECT * FROM source_feedback ORDER BY chat_id DESC,source_id LIMIT 5000")]
