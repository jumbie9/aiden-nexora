"""Explicit user-owned durable notes in the existing SQLite database."""
import re
from . import store
LIMIT=100
def init():
    with store.connect() as c:c.execute("CREATE TABLE IF NOT EXISTS personal_memory(key TEXT PRIMARY KEY,value TEXT NOT NULL,updated TEXT NOT NULL)")
def clean_key(k):
    k=re.sub(r"\s+"," ",k.lower().strip())
    if not re.fullmatch(r"[a-z0-9][a-z0-9 _-]{0,59}",k):raise ValueError("Choose a short memory name using letters, numbers and spaces.")
    return k
def save(key,value):
    key=clean_key(key);value=value.strip()
    if not 1<=len(value)<=500:raise ValueError("Memory must contain 1–500 characters.")
    # Discourage storing obvious credentials; not a secret-detection guarantee.
    if re.search(r"\b(?:password|api[ _-]?key|access[ _-]?token|secret key|private key|ssn)\b",key+" "+value,re.I):raise ValueError("Do not store credentials or sensitive identifiers in AI memory.")
    init()
    with store.connect() as c:
        c.execute("BEGIN IMMEDIATE")
        if not c.execute("SELECT 1 FROM personal_memory WHERE key=?",(key,)).fetchone() and c.execute("SELECT COUNT(*) FROM personal_memory").fetchone()[0]>=LIMIT:raise ValueError("Memory is full. Remove an old note first.")
        c.execute("INSERT OR REPLACE INTO personal_memory VALUES (?,?,?)",(key,value,store.now()))
    return key
def rows():
    init()
    with store.connect() as c:return [dict(r) for r in c.execute("SELECT * FROM personal_memory ORDER BY updated DESC,key")]
def remove(key):
    key=clean_key(key);init()
    with store.connect() as c:return bool(c.execute("DELETE FROM personal_memory WHERE key=?",(key,)).rowcount)
def relevant(q):
    terms=store.words(q)
    return [{"key":r["key"],"value":r["value"]} for r in rows() if terms & store.words(r["key"]+" "+r["value"])][:6]
