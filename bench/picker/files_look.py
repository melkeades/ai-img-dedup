import pickle,sys,re,numpy as np; from collections import defaultdict; from pathlib import Path
sys.path[:0]=[str(Path(__file__).parent.parent),str(Path(__file__).parents[2])]; from clues import truth; import quality
R=pickle.load(open(sys.argv[1],"rb")); H,MO,LE,TO,GR=(quality.NAMES.index(k) for k in ("huegap","more","less","tone","colourless")); T=defaultdict(list); Z=[]
for q in R:
    n=len(q["files"])
    for (i,j),x in q["clues"].items():
        a,b=q["lab"][i],q["lab"][j]; t=truth(a,b)
        if t>1: continue
        kind=lambda v: "plain" if not v["edits"] and v["area"]==1 else "crop" if not v["edits"] else "+".join(sorted(set(v["edits"])-{"rot90","mirror","flip"})) or "turned"
        w="worse one is: "+kind(b if t==0 else a)+("" if kind(a if t==0 else b) in("plain","turned") else " | better one edited or cropped"); ok_new=(q["score"][i,j]>0)==(t==0) if q["seen"][i,j] else None; ok_old=(q["good"][i,j]>q["good"][j,i])==(t==0); T[w].append((ok_new,ok_old,abs(x[H]),max(x[MO],-x[LE]),abs(x[TO]),abs(x[GR]))); Z.append((a["variant"],b["variant"],t,q["score"][i,j],ok_new,ok_old))
print(f"{'':72}{'pairs':>6}{'network':>9}{'today':>7}{'seen':>6}   colour apart (mid, 95%)   shows more")
for w,v in sorted(T.items(),key=lambda t:-len(t[1])):
    if len(v)<12: continue
    s=[x for x in v if x[0] is not None]; h=np.array([x[2:] for x in v]); print(f"{w[:72]:72}{len(v):>6}{np.mean([x[0] for x in s]) if s else 0:>9.1%}{np.mean([x[1] for x in v]):>7.1%}{len(s)/len(v):>6.0%}   {np.median(h[:,0]):5.1f} {np.percentile(h[:,0],95):6.1f}   {np.median(h[:,1]):.3f}   tone {np.median(h[:,2]):.2f}")
bad=defaultdict(int)
for a,b,t,s,n,o in Z:
    if n is False: g,w=(a,b) if t==0 else (b,a); bad[f"{g} lost to {w}"]+=1
print("network's most common mistakes:",sorted(bad.items(),key=lambda t:-t[1])[:22])
