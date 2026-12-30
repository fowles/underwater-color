# SPDX-License-Identifier: MIT
"""Shared inputs for final.py: argv = out.npz cache_dir... (duplicate photos kept once)"""
import sys,numpy as np
from pathlib import Path
from multiprocessing import Pool
from round2 import split,fit_row,mix,features,anchors
def one(p):
    d=np.load(p); x=d["x"].reshape(-1,3); y=d["y"].reshape(-1,3); i=np.random.default_rng(1).choice(len(x),20000,replace=len(x)<20000); return x[i],y[i],x[:,0].mean()
if __name__=="__main__":
    ps={}
    for d in sys.argv[2:]:
        for p in sorted(Path(d).glob("*.npz")): ps.setdefault(p.stem,p)
    names=np.array(sorted(ps))
    with Pool(8) as q: R=q.map(one,[ps[n] for n in names],chunksize=16)
    X=np.array([r[0] for r in R]); Y=np.array([r[1] for r in R]); mr=np.array([r[2] for r in R]); dv,f=split(names)
    # the locked dives never touch the red row either
    P=fit_row(X[f>=0],Y[f>=0],mr[f>=0]); out={k:[] for k in("m","a","b","pct","pctmix","rich")}
    for s in range(0,len(X),64):
        x=X[s:s+64]; m=mix(x,mr[s:s+64],P); a,b=anchors(m,"lvl"); out["m"].append(m[:,:3000].astype(np.float32)); out["a"].append(a); out["b"].append(b)
        for k in("pct","pctmix","rich"): out[k].append(features(x.astype(float),m,k))
    np.savez(sys.argv[1],names=names,dv=dv,f=f,mr=mr,P=P,Y=Y[:,:3000],**{k:np.concatenate(v) for k,v in out.items()}); print(len(names),"photos",P.round(3).tolist())
