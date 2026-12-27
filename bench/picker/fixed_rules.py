"""How far fixed rules get on the final test. The rules are 20 checks in a fixed order (one number, one limit each); the first that speaks decides.
Order and limits are chosen on the training photos, the scores are from the final test: python bench/picker/fixed_rules.py"""
import sys, json, numpy as np
from pathlib import Path
D = Path(__file__).resolve().parent; sys.path[:0] = [str(D), str(D.parent.parent)]
from dataset import order; from quality import NAMES; from final import load, pick, EDIT
D = Path("G:/ai-img-dedup-models/datasets"); rng = np.random.default_rng(3)
def fams(k):
    for f in sorted((D/k).glob("families-*.json")):
        q = json.load(open(f)); X = np.load(f.parent/f.name.replace("families","small").replace("json","npy"), mmap_mode="r"); assert len(q)==len(X)
        for r, x in zip(q, X): yield r, x
def pairs(k, cap=60):
    out = []
    for r, x in fams(k):
        if r["kind"] not in ("png","camera"): continue
        K = order(r["tree"]); N = len(r["tree"]); I, J = np.triu_indices(N,1); mv = np.array(r["moved"])<.05
        for t in rng.permutation(len(I))[:cap]:
            a,b = I[t],J[t]
            if mv[a] and mv[b] or K[a,b]==K[b,a]: continue
            v = np.array(x[t]); out.append(v if K[a,b] else swap(v))
    return np.array(out)
def swap(x):
    y = -x; m,l,h = (NAMES.index(k) for k in ("more","less","huegap")); y[...,m],y[...,l],y[...,h] = -x[...,l],-x[...,m],x[...,h]; return y
use = [i for i,n in enumerate(NAMES) if n not in ("huegap","more","less","camera")]
T = np.concatenate([pairs("train"), pairs("train-camera")]); print("training pairs", len(T))
rules, left = [], T[:, :]
for p in (.995,.99,.98,.97,.95,.92,.9,.85,.8,.7,.6,.5):
    while len(left) > 200:
        best = None
        for i in use:
            for s in (1,-1):
                v = left[:,i]*s; a = np.abs(v); 
                for th in np.quantile(a[a>0], np.linspace(0,.98,40)) if (a>0).any() else []:
                    on = a>=th; c = on.sum()
                    if c < 100: continue
                    acc = (v[on]>0).mean()
                    if acc>=p and (best is None or c>best[0]): best=(c,i,s,th,acc)
        if best is None: break
        c,i,s,th,acc = best; rules.append((i,s,th,acc)); left = left[~(np.abs(left[:,i])>=th)]
print(len(rules), "rules; first:", [(NAMES[i],s,round(float(t),3),round(float(a),3)) for i,s,t,a in rules[:8]])
def listed(x):
    o = np.zeros(len(x)); done = np.zeros(len(x),bool)
    for i,s,th,acc in rules:
        on = (np.abs(x[:,i])>=th)&~done; o[on] = np.sign(x[on,i]*s)*np.log(acc/(1.0001-acc)+1e-9); done|=on
    return o
def single(i): 
    s = np.sign(np.mean(np.sign(T[:,i]))); return lambda x: s*x[:,i]
ones = sorted(use, key=lambda i: -np.mean(np.sign(T[:,i])*np.sign(np.mean(np.sign(T[:,i])))>0))[:3]
M = {"more pixels": lambda x: x[:,NAMES.index("pixels")], **{f"one number: {NAMES[i]}": single(i) for i in ones}, "tuned list of fixed rules": listed}
for which in ("test","test-camera"):
    net = {r["src"]+r["kind"]: r for r in load(which,"v2-0,v2-1")}; Q = [(r,np.array(x)) for r,x in fams(which) if r["kind"] in ("png","camera")]; Q=[(r,x,net[r["src"]+r["kind"]]) for r,x in Q]
    N = len(Q[0][0]["tree"]); I,J = np.triu_indices(N,1); lab=[t[1] for t in Q[0][0]["tree"]]; ed=np.array([any(e in l for e in EDIT) for l in lab])
    names=["biggest file",*M,"old small model","MLP best pick"]; ms={n:[] for n in names}
    for r,x,q in Q:
        for n,f in M.items():
            s=f(x); m=np.zeros((N,N)); m[I,J]=s; m[J,I]=-s; ms[n].append(m)
        b=np.array(r["bytes"],float); ms["biggest file"].append(b[:,None]-b[None]); ms["old small model"].append(q["S"][-1]); ms["MLP best pick"].append(q["S"][:-1].mean(0))
    print(f"\n== {which}: {len(Q)} photos, {N-1} copies each"); 
    print(f"{'original picked':30}{'pair plain':>11}{'pair edit':>11}{'10 plain':>10}{'10 edited':>11}{'bmp case':>10}")
    G=[]; r0=np.random.default_rng(1)
    for q,(r,x,_) in enumerate(Q):
        mv=np.array(r["moved"])>=.05
        for plain in (1,0):
            al=[j for j in range(1,N) if mv[j] and not(plain and ed[j])]
            if len(al)>=9:
                for _ in range(12): G.append((q,plain,r0.permutation(np.r_[0,r0.choice(al,9,replace=False)])))
    keep={}
    for n in names:
        m=np.array(ms[n]); mv=np.array([r["moved"] for r,_,_ in Q])>=.05; w=m[:,0,:]>0
        g=np.array([(q,p,k[pick(m[q],k)[0]]==0) for q,p,k in G]); keep[n]=g; bm=[j for j,l in enumerate(lab) if "10x" in l][0]
        print(f"{n:30}{w[mv&~ed].mean():11.1%}{w[mv&ed].mean():11.1%}{g[g[:,1]==1,2].mean():10.1%}{g[g[:,1]==0,2].mean():11.1%}{w[:,bm].mean():10.1%}")
    for p,t in ((1,"plain"),(0,"edited")):
        a,b=(np.array([g[(g[:,0]==q)&(g[:,1]==p),2].mean() for q in range(len(Q)) if ((g[:,0]==q)&(g[:,1]==p)).any()]) for g in (keep["MLP best pick"],keep["tuned list of fixed rules"]))
        B=[(d:=(a-b)[r0.integers(0,len(a),len(a))]).mean() for _ in range(2000)]; print(f"groups of 10 {t}: network better on {np.mean(a>b):.0%} of photos, same {np.mean(a==b):.0%}, worse {np.mean(a<b):.1%}; gain {np.mean(a-b):.1%} (95%: {np.quantile(B,.025):.1%} to {np.quantile(B,.975):.1%}), {len(a)} photos; net {a.mean():.1%} 95% {np.quantile([a[r0.integers(0,len(a),len(a))].mean() for _ in range(2000)],[.025,.975])}")
