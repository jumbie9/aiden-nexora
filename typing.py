"""Conservative typo assistance for local routing; original user text stays intact."""
import re
TYPO={"weazther":"weather","wetaher":"weather","waether":"weather","wheather":"weather","weater":"weather","wether":"weather","wather":"weather","weahter":"weather","weathr":"weather","forecats":"forecast","forcast":"forecast","temprature":"temperature","tempature":"temperature","temperture":"temperature","waht":"what","whta":"what","whats":"what's","teh":"the","serach":"search","seach":"search","onlne":"online","onine":"online","tomorow":"tomorrow","tommorow":"tomorrow","pleae":"please","plase":"please","helo":"hello","helllo":"hello","hwo":"how"}
def routing_text(q):
    return re.sub(r"\b[A-Za-z]+\b",lambda m:TYPO.get(m.group().lower(),m.group()),q)
def distance(a,b):
    """Optimal string alignment edit distance (including adjacent transposition)."""
    a,b=a.casefold(),b.casefold()
    d=[[0]*(len(b)+1) for _ in range(len(a)+1)]
    for i in range(len(a)+1):d[i][0]=i
    for j in range(len(b)+1):d[0][j]=j
    for i in range(1,len(a)+1):
        for j in range(1,len(b)+1):
            d[i][j]=min(d[i-1][j]+1,d[i][j-1]+1,d[i-1][j-1]+(a[i-1]!=b[j-1]))
            if i>1 and j>1 and a[i-1]==b[j-2] and a[i-2]==b[j-1]:d[i][j]=min(d[i][j],d[i-2][j-2]+1)
    return d[-1][-1]
def rank_names(query,names):
    # Longer names allow up to two edits. Short names must be much more exact.
    q=query.strip().casefold()
    limit=0 if len(q)<4 else 1 if len(q)<7 else 2
    ranked=[]
    for name in set(names):
        if not isinstance(name,str) or abs(len(name)-len(q))>limit:continue
        d=distance(q,name)
        if d<=limit:ranked.append((d,name))
    return sorted(ranked,key=lambda row:(row[0],row[1].casefold()))
