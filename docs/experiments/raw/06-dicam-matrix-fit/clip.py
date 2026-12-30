# SPDX-License-Identifier: MIT
"""Two ways to stop highlights clipping, on held-out folds of the search dives. argv as locked.py's first two, then cache dirs."""
import sys,numpy as np
from pathlib import Path
from multiprocessing import Pool
from scipy_free import net_levels
z=np.load(sys.argv[1]); M=np.load(sys.argv[2]); f=z["f"]; paths={}
for d in sys.argv[3:]:
    for p in Path(d).glob("*.npz"): paths.setdefault(p.stem,p)
def knee(v,t): return np.where(v>t,255-(255-t)*np.exp(-(np.maximum(v,t)-t)/(255-t)),v)
V={"as fitted":lambda v:v,**{f"roll-off above {t}":(lambda v,t=t:knee(v,t)) for t in(215,225,235,245)}}
CAPS=(255,262,270)
def one(i):
    d=np.load(paths[str(z["names"][i])]); x,y=d["x"],d["y"]; b,w,m=net_levels(x,M,int(f[i]),z["P"]); lo,hi=np.percentile(m,[.4,99.9],axis=0)
    j=np.random.default_rng(2).choice(len(m),20000); Y=y.reshape(-1,3)[j].astype(float); r=[]
    def s(o): o=np.rint(np.clip(o,0,255)); return np.sqrt(((o-Y)**2).mean()),(o>=255).mean()
    base=b+(m[j]-lo)*(w-b)/np.maximum(hi-lo,1); r=[s(k(base)) for k in V.values()]
    for c in CAPS: r.append(s(b+(m[j]-lo)*(np.minimum(w,c)-b)/np.maximum(hi-lo,1)))
    return r
if __name__=="__main__":
    I=np.random.default_rng(0).choice(np.where(f>=0)[0],600,replace=False)
    with Pool(8) as p: R=np.array(p.map(one,I,chunksize=10))
    for n,r in zip([*V,*[f"white capped at {c}" for c in CAPS]],R.transpose(1,0,2)): print(f"{n:22} RMSE {np.median(r[:,0]):.2f} p90 {np.percentile(r[:,0],90):.1f} | clipped mean {r[:,1].mean():.2%}, photos with >2% clipped {(r[:,1]>.02).mean():.1%}")
