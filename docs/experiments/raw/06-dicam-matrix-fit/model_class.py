# SPDX-License-Identifier: MIT
"""How much of raw DICAM is one global color matrix per photo?"""
import sys, os
os.environ["OMP_NUM_THREADS"]="1"; os.environ["VECLIB_MAXIMUM_THREADS"]="1"
from pathlib import Path
from multiprocessing import Pool
import numpy as np
from underwater_color import correct

def rmse(a,b): return float(np.sqrt(np.mean((np.clip(a,0,255)-b)**2)))
def ls(A,y): return np.linalg.lstsq(A,y,rcond=None)[0]

def curve(x,y):
    out=np.empty_like(y)
    for c in range(3):
        xi=np.rint(np.clip(x[:,c],0,255)).astype(int); n=np.bincount(xi,None,256); s=np.bincount(xi,y[:,c],256)
        out[:,c]=(s/np.maximum(n,1))[xi]
    return out

def one(p):
    d=np.load(p); xi,yi=d["x"],d["y"]; X=xi.reshape(-1,3).astype(float); Y=yi.reshape(-1,3).astype(float)
    idx=np.random.default_rng(0).choice(len(X),min(30000,len(X)),replace=False)
    # fitted and scored on the same sampled pixels
    x,y=X[idx],Y[idx]; one_=np.ones((len(x),1)); A=np.hstack([x,one_])
    r={"mean_red":X[:,0].mean(),"none":rmse(x,y)}
    r["affine"]=rmse(np.stack([np.c_[x[:,c],one_]@ls(np.c_[x[:,c],one_],y[:,c]) for c in range(3)],1),y)
    M=ls(A,y); m=A@M; r["matrix"]=rmse(m,y); r["matrix_rgb"]=[rmse(m[:,c],y[:,c]) for c in range(3)]
    r["M"]=M.T
    r["matrix_curve"]=rmse(curve(m,y),y)
    q=np.hstack([A,x**2/255,x[:,[0]]*x[:,[1]]/255,x[:,[0]]*x[:,[2]]/255,x[:,[1]]*x[:,[2]]/255]); r["quadratic"]=rmse(q@ls(q,y),y)
    # red matrix row, green/blue diagonal: the hue-shift shape, free coefficients
    s=m.copy()
    for c in (1,2):
        B=np.c_[x[:,c],one_]; s[:,c]=B@ls(B,y[:,c])
    r["redrow"]=rmse(s,y)
    h,w=xi.shape[:2]; yy,xx=np.divmod(idx,w)
    P=np.c_[A,yy/h,xx/w]; r["matrix_xy"]=rmse(P@ls(P,y),y)
    r["hue_shift"]=rmse(correct._hue_shift_exact(xi).reshape(-1,3)[idx],y)
    r["channel_stretch"]=rmse(correct.channel_stretch(xi).reshape(-1,3)[idx].astype(float),y)
    best=(1e9,0)
    for a in range(0,111,5):
        mr=correct._mix_red(xi,correct._hue_shift_row(a)); lo,hi=correct._percentile_bounds(mr,.4,99.9)
        e=rmse((mr.reshape(-1,3)[idx]-lo)*255/(hi-lo),y); best=min(best,(e,a))
    r["hs_best_angle"],r["angle"]=best
    if "diveplus" in d:
        z=d["diveplus"].reshape(-1,3)[idx].astype(float); r["dp_vs_dicam"]=rmse(z,y); r["dp_vs_hs"]=rmse(correct._hue_shift_exact(xi).reshape(-1,3)[idx],z)
    r["name"]=Path(p).stem
    return r

if __name__=="__main__":
    ps=sorted(Path(sys.argv[1]).glob("*.npz"))
    with Pool(8) as pool: R=pool.map(one,ps,chunksize=8)
    import pickle; pickle.dump(R,open(sys.argv[2],"wb"))
    mr=np.array([r["mean_red"] for r in R]); print("n",len(R),"dives",len({r["name"].split("__")[0] for r in R}))
    ks=["none","channel_stretch","hue_shift","hs_best_angle","affine","redrow","matrix","matrix_xy","matrix_curve","quadratic"]
    bins=[(0,256),(0,10),(10,30),(30,60),(60,100),(100,256)]
    print(f"{'median (p90) RMSE to raw DICAM; mean red:':42}"+"".join(f"{f'{a}-{b}':>14}" for a,b in bins))
    print(f"{'photos':42}"+"".join(f"{((mr>=a)&(mr<b)).sum():14}" for a,b in bins))
    for k in ks:
        v=np.array([r[k] for r in R]); print(f"{k:42}"+"".join(f"{np.median(v[(mr>=a)&(mr<b)]):7.1f} ({np.percentile(v[(mr>=a)&(mr<b)],90):4.1f})" if ((mr>=a)&(mr<b)).any() else f"{'-':>14}" for a,b in bins))
    v=np.array([r["matrix_rgb"] for r in R]); print("matrix residual per channel median",np.median(v,0).round(1))
    M=np.array([r["M"] for r in R])
    for a,b in bins:
        s=(mr>=a)&(mr<b)
        if s.any(): print(f"median M, mean red {a}-{b} (rows R G B; cols r g b offset)\n",np.median(M[s],0).round(3)); print(" IQR\n",(np.percentile(M[s],75,0)-np.percentile(M[s],25,0)).round(3))
    an=np.array([r["angle"] for r in R]); print("best angle median by bin",[(b,float(np.median(an[(mr>=b[0])&(mr<b[1])]))) for b in bins if ((mr>=b[0])&(mr<b[1])).any()])
    dp=[(r["dp_vs_dicam"],r["dp_vs_hs"]) for r in R if "dp_vs_dicam" in r]
    if dp: print("Dive+ pairs",len(dp),"median RMSE dive+ vs dicam / vs hue-shift",np.median(dp,0).round(1))
