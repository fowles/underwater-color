import sys; S=sys.argv[1]; sys.path[:0]=["docs/methods/figures",S+"/exp"]
import numpy as np, mixcheck as m, hue_shift_adaptive as h
from pathlib import Path
R=np.load(S+"/mixcheck.npy"); N=np.array(sorted(m.paths)); L=R[:,4]==1; D=~np.isnan(R[:,5]); dv=np.array([n.split("__")[0] for n in N])
for t,q,i in(("DICAM locked",L,1),("Dive+",D,5),("Dive+ locked",D&L,5)):
    print(t,q.sum(),"old med/p90",np.percentile(R[q,i],[50,90]).round(1),"new",np.percentile(R[q,i+1],[50,90]).round(1),"new closer",f"{(R[q,i+1]<R[q,i]).mean():.0%}","dives",len(set(dv[q])))
rng=np.random.default_rng(0); g=[np.where(D&(dv==d))[0] for d in sorted(set(dv[D]))]; b=[]
for _ in range(4000):
    j=np.concatenate([g[i] for i in rng.integers(0,len(g),len(g))]); b.append(np.median(R[j,6])-np.median(R[j,5]))
print("Dive+ change in median, 95%",np.percentile(b,[2.5,97.5]).round(2)); print("old vs new median rmse",np.median(R[:,3]).round(1),"p90",np.percentile(R[:,3],90).round(1))
for k in("c0b4d649f8a46851","8293803255eacaf1","f9fda79ab3e46c22"):
    n=[x for x in N if k in x]
    for q in n:
        d=np.load(m.paths[q]); x,y=d["x"],d["y"].astype(float); r=lambda p:np.sqrt(((p.astype(float)-y)**2).mean()).round(1)
        print(q,"old",r(m.old(x)),"new hue-shift",r(m.correct.hue_shift(x)),"adaptive",r(h.enhance(x)))
