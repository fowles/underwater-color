import sys; sys.path.insert(0,"docs/methods/figures")
import numpy as np
from pathlib import Path
from multiprocessing import Pool
from PIL import Image,ImageDraw,ImageFont
import hue_shift_adaptive as h
from underwater_color import correct
S=sys.argv[1]; z=np.load(S+"/prep.npz"); f=dict(zip(z["names"].tolist(),z["f"].tolist())); paths={}
for d in("cache","cache_more"):
    for p in Path(S,d).glob("*.npz"): paths.setdefault(p.stem,p)
OLD=(92.,90,81,78,77,76,62,20)
def old(x):
    t=np.radians(np.interp(x[...,0].mean(),correct.HUE_SHIFT_MEAN_RED,OLD)); u,w=np.cos(t),np.sin(t)
    m=correct._mix_red(x,(.299+.701*u+.168*w,.587-.587*u+.33*w,.114-.114*u-.497*w)); lo,hi=correct._percentile_bounds(m,.4,99.9); return h.as_uint8((m-lo)*255/(hi-lo))
def unused(x):
    m=h.rebuilt(x); lo,hi=correct._percentile_bounds(m,.4,99.9); return h.as_uint8((m-lo)*255/(hi-lo))
def one(n):
    d=np.load(paths[n]); x,y=d["x"],d["y"].astype(float); a=old(x).astype(float); b=correct.hue_shift(x).astype(float); r=lambda p,q:np.sqrt(((p-q)**2).mean())
    dp=d["diveplus"].astype(float) if "diveplus" in d else None
    return [x[...,0].mean(),r(a,y),r(b,y),r(a,b),f[n]<0,np.nan if dp is None else r(a,dp),np.nan if dp is None else r(b,dp),r(a[...,0],b[...,0]),(b-a)[...,0].mean()]
if __name__=="__main__":
    with Pool(8) as p: R=np.array(p.map(one,sorted(paths),chunksize=16))
    np.save(S+"/mixcheck.npy",R); L=R[:,4]==1
    print("locked: hue-shift vs DICAM",np.median(R[L,1]).round(1),"| new mix",np.median(R[L,2]).round(1),"closer on",f"{(R[L,2]<R[L,1]).mean():.0%}")
    D=~np.isnan(R[:,5]); 
    for t,q in(("all",D),("locked",D&L)): print("Dive+ pairs",t,q.sum(),"hue-shift",np.median(R[q,5]).round(1),"new mix",np.median(R[q,6]).round(1),"closer on",f"{(R[q,6]<R[q,5]).mean():.0%}")
    for l,k in((0,10),(10,30),(30,60),(60,100),(100,256)):
        q=(R[:,0]>=l)&(R[:,0]<k); dq=q&D; print(f"mean red {l}-{k}: n={q.sum()} differs from hue-shift by {np.median(R[q,3]):.1f} (red channel {np.median(R[q,7]):.1f}, mean red change {np.median(R[q,8]):+.1f}); DICAM {np.median(R[q&L,1]):.1f}->{np.median(R[q&L,2]):.1f}; Dive+ n={dq.sum()} {np.median(R[dq,5]):.1f}->{np.median(R[dq,6]):.1f}")
