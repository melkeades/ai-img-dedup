"""Rebuild random families of the dataset from scratch and compare them with what is on disk: python bench/picker/verify.py"""
import json,sys,os; sys.path.insert(0,"bench/picker"); import dataset as D, numpy as np; from pathlib import Path; from multiprocessing import Pool
R=Path("G:/ai-img-dedup-models/datasets")
def same(a):
    k,part,i,row,seeds=a; f=D.tested if k=="test" else D.family; p=np.load(R/k/f"pieces-{part}.npy",mmap_mode="r")[i]
    for s in seeds:
        g=f(tuple(s) if not isinstance(s[1],list) else (s[0],tuple(s[1]),s[2]))
        if g and g[0]["bytes"]==row["bytes"]: return k,s[0],bool((g[1]==p).all()),json.loads(json.dumps(g[0]["tree"]))==row["tree"]
    return k,row["kind"],False,False
if __name__=="__main__":
    todo=[]; r=np.random.default_rng(2)
    for k in ("train","test"):
        J={}; [J.setdefault(str(s[1]),[]).append(s) for s in json.load(open(R/f"{k}.json"))]
        for f in sorted((R/k).glob("families-*.json")):
            part=f.stem.split("-")[1]; q=json.load(open(f)); p=np.load(R/k/f"pieces-{part}.npy",mmap_mode="r"); bad=[]; n=0
            for i in range(0,len(q),max(1,len(q)//40)):
                for v,m in enumerate(q[i]["moved"]):
                    if v and m==0:
                        n+=1; e=np.abs(p[i][:,v].astype(int)-p[i][:,0]); 
                        if e.max(): bad.append((q[i]["kind"],q[i]["tree"][v][1],int(e.max()),f"{(e>0).mean():.4%}"))
            print(k,part,n,"copies marked unchanged, not exactly:",bad[:4],flush=True)
            todo+=[(k,part,int(i),q[i],J[q[i]["src"]]) for i in r.choice(len(q),10 if k=="train" else 4,replace=False)]
    with Pool(14) as pool: O=pool.map(same,todo,1)
    for k in ("train","test"): o=[x for x in O if x[0]==k]; print(k,"rebuilt",len(o),"| pixels identical to the disk:",sum(x[2] for x in o),"| same history:",sum(x[3] for x in o),"| kinds",{x[1] for x in o},[x for x in o if not(x[2] and x[3])][:4])
