import json,sys,numpy as np,torch
from closed_form import hats
from underwater_color import correct
S=sys.argv[1]; z=np.load(S+"/pack.npz"); mr=z["mr"]; H=hats(mr); F=z["f"]; N=len(mr); X=z["x"][:,:8000].astype(float); Y=z["y"][:,:8000].astype(float)
rows={"today's row":np.array([correct._hue_shift_row(correct._hue_shift_angle(m)) for m in mr])}
for name,m in (("new row, by mean red","row_stats"),("new row, by all statistics","rowpred_stats")):
    R=np.zeros((N,3))
    for f in range(5):
        d=json.load(open(f"{S}/cf/{m}_{f}.json")); i=d["idx"]; r=H[i]@np.array(d["P"]["rat"])
        if "ratw" in d["P"]: r=r+F[i]@np.array(d["P"]["ratw"]).T
        r=np.c_[np.ones(len(i)),r]; R[i]=r/np.maximum(r.sum(1,keepdims=True),.5)
    rows[name]=R
def fit(A,y): return A@np.linalg.lstsq(A,y,rcond=None)[0]
E={k:np.zeros((N,2)) for k in [*rows,"each photo's own row"]}
for i in range(N):
    x,y=X[i],Y[i]; o=np.ones(len(x)); gb=[((np.clip(fit(np.c_[x[:,c],o],y[:,c]),0,255)-y[:,c])**2).mean() for c in (1,2)]
    for k in E:
        A=np.c_[x,o] if k not in rows else np.c_[np.clip(x@rows[k][i],0,255),o]
        r=((np.clip(fit(A,y[:,0]),0,255)-y[:,0])**2).mean(); E[k][i]=np.sqrt(r),np.sqrt((r+sum(gb))/3)
b=[(0,256),(0,10),(10,30),(30,60),(60,100),(100,256)]
print("ideal levels per photo; median RMSE red channel / all channels, by mean red",b)
for k,e in E.items(): print(f"{k:28}"+"".join(f"{np.median(e[(mr>=l)&(mr<h),0]):7.1f}/{np.median(e[(mr>=l)&(mr<h),1]):4.1f}" for l,h in b)," p90 all",round(np.percentile(e[:,1],90),1))
