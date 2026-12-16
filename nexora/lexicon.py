"""Inspectable symbolic vocabulary derived from indexed public knowledge; not a sentient language."""
from collections import Counter
import hashlib
from . import store
def vocabulary():
    counts=Counter()
    with store.connect() as c:
        for r in c.execute("SELECT title,body FROM knowledge ORDER BY at DESC LIMIT 500"):
            counts.update(store.words(r["title"]+" "+r["body"]))
    return [{"word":word,"symbol":"AE-"+hashlib.sha256(word.encode()).hexdigest()[:12].upper(),"records":n} for word,n in sorted(counts.items(),key=lambda x:(-x[1],x[0]))[:50] if n>=2]
