# SPDX-License-Identifier: MIT
"""Fit closed forms that PREDICT raw DICAM's matrix from image statistics,
5-fold cross-validated by dive. argv: cache outdir model fold(-1 = all data)"""
import sys, json
from pathlib import Path
import numpy as np, torch
from underwater_color import correct
torch.set_num_threads(1)
KN=np.array(correct.HUE_SHIFT_MEAN_RED); LO,HI=.4,99.9

def hats(v): return np.stack([np.interp(v,KN,np.eye(len(KN))[k]) for k in range(len(KN))],-1)
def feats(x):   # x HxWx3 float; small vector of image statistics for M5
    p=np.percentile(x.reshape(-1,3),[LO,50,HI],axis=0)/255
    return np.r_[1,p.ravel(),x.reshape(-1,3).mean(0)/255]

def init(model):
    row=np.array([correct._hue_shift_row(a) for a in correct.HUE_SHIFT_ANGLES])
    P={}
    if model in("angle","angle_stats"): P["ang"]=torch.tensor(np.array(correct.HUE_SHIFT_ANGLES)/90)
    if model in("row","row_levels","full","full_stats","row_stats","rowpred","rowpred_stats"): P["rat"]=torch.tensor(row[:,1:]/row[:,:1])
    if model in("levels","row_levels","full"): P["lev"]=torch.tensor([[0.,0,0],[1,1,1]],dtype=torch.float64)
    if model in("full","full_stats"): P["off"]=torch.zeros(4,dtype=torch.float64)
    if model.startswith("rowpred"): P["ratw"]=torch.zeros(2,13,dtype=torch.float64)
    if model.endswith("_stats"):
        w=torch.zeros(6,13,dtype=torch.float64); w[3:,0]=1; P["levw"]=w
    return {k:v.clone().double().requires_grad_() for k,v in P.items()}

def forward(P,X,H,F,quant=None):
    """X: B,N,3 in 0..255. Returns prediction and the parameters used."""
    if "ang" in P or "rat" not in P:
        ang=(P["ang"]*90) if "ang" in P else torch.tensor(correct.HUE_SHIFT_ANGLES,dtype=torch.float64)
        h=torch.deg2rad(H@ang); u,w=torch.cos(h),torch.sin(h)
        row=torch.stack([.299+.701*u+.168*w,.587-.587*u+.330*w,.114-.114*u-.497*w],-1)
    else:
        rt=H@P["rat"]+(F@P["ratw"].T if "ratw" in P else 0); row=torch.cat([torch.ones_like(rt[:,:1]),rt],-1)
        row=row/row.sum(-1,keepdim=True).clamp(min=.5)   # neutral stays neutral, so clipping behaves
    off=P.get("off"); Z=torch.zeros(len(X),dtype=torch.float64); O=Z+1
    if off is None: M=torch.stack([row,torch.stack([Z,O,Z],-1),torch.stack([Z,Z,O],-1)],1)
    else: M=torch.stack([row,torch.stack([Z+off[0],O,Z+off[1]],-1),torch.stack([Z+off[2],Z+off[3],O],-1)],1)
    m=(X@M.transpose(1,2)).clamp(0,255)
    q=torch.quantile(m,torch.tensor([LO/100,HI/100],dtype=torch.float64),dim=1)
    lo,hi=q[0],q[1]
    if "levw" in P: t=(F@P["levw"].T); tl,th=t[:,:3],t[:,3:]
    elif "lev" in P: tl,th=P["lev"][0].expand(len(X),3),P["lev"][1].expand(len(X),3)
    else: tl,th=torch.zeros_like(lo),torch.ones_like(lo)
    g=255*(th-tl)/(hi-lo).clamp(min=1)
    return ((m-lo[:,None])*g[:,None]+255*tl[:,None]).clamp(0,255)

def load(cache,N):
    ps=sorted(Path(cache).glob("*.npz")); xs,ys,hs,fs,dp=[],[],[],[],[]
    for p in ps:
        d=np.load(p); x=d["x"].reshape(-1,3); y=d["y"].reshape(-1,3)
        i=np.random.default_rng(1).choice(len(x),N,replace=len(x)<N)
        xs.append(x[i]); ys.append(y[i]); hs.append(x[:,0].mean()); fs.append(feats(d["x"].astype(float)))
        dp.append(d["diveplus"].reshape(-1,3)[i] if "diveplus" in d else None)
    return ps,np.array(xs),np.array(ys),np.array(hs),np.array(fs),dp

if __name__=="__main__":
    cache,out,model,fold=sys.argv[1],Path(sys.argv[2]),sys.argv[3],int(sys.argv[4])
    z=np.load(cache); ps=z["names"]; X=torch.tensor(z["x"]).double(); Y=torch.tensor(z["y"]).double(); mr=z["mr"]; F=torch.tensor(z["f"])
    H=torch.tensor(hats(mr)); dv=np.array([p.split("__")[0] for p in ps]); u=np.unique(dv); np.random.default_rng(0).shuffle(u)
    f=np.array([list(u).index(d)%5 for d in dv]); tr=np.where(f!=fold)[0]; te=np.where(f==fold)[0] if fold>=0 else tr
    P=init(model); n=2500
    if P:
        opt=torch.optim.Adam(P.values(),lr=.02); rng=np.random.default_rng(0); T=300
        sch=torch.optim.lr_scheduler.CosineAnnealingLR(opt,T)
        for t in range(T):
            b=torch.tensor(rng.choice(tr,64,replace=False)); o=forward(P,X[b,:n],H[b],F[b])
            # 1e-4 smoothness on the tables keeps thin mean-red bins from wandering
            loss=((o-Y[b,:n])**2).mean((1,2)).add(1e-3).sqrt().mean()
            for k in("rat","ang"):
                if k in P: loss=loss+.2*((P[k][2:]-2*P[k][1:-1]+P[k][:-2])**2).sum()
            opt.zero_grad(); loss.backward(); opt.step(); sch.step()
    with torch.no_grad(): e=torch.cat([((forward(P,X[b],H[b],F[b])-Y[b])**2).mean((1,2)).sqrt() for b in torch.tensor(te).split(64)]).numpy()
    json.dump({"model":model,"fold":fold,"idx":te.tolist(),"rmse":e.tolist(),"P":{k:v.detach().numpy().round(4).tolist() for k,v in P.items()}},open(out/f"{model}_{fold}.json","w"))
