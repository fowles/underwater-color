# SPDX-License-Identifier: MIT
"""Round 2: predict each channel's gain and offset better.
argv: pack outdir param feats model train_fraction
param: lvl (output at the 0.4/99.9 percentiles) | ms (output mean and std)
feats: base (round 1's 12) | rich;  model: lin | mlp
14 dives are locked: never fitted, never used to choose."""
import sys,json
import numpy as np,torch
from closed_form import hats
from underwater_color import correct
torch.set_num_threads(1); torch.manual_seed(0)
LUMA=np.array([.299,.587,.114])

def split(names):
    dv=np.array([n.split("__")[0] for n in names]); u=np.unique(dv); np.random.default_rng(7).shuffle(u)
    lock=np.isin(dv,u[:14]); rest=list(u[14:]); f=np.array([-1 if l else rest.index(d)%5 for d,l in zip(dv,lock)])
    return dv,f

def fit_row(X,Y,mr):
    """Red row by mean red, fitted with every photo's own ideal levels."""
    H=torch.tensor(hats(mr)); x=torch.tensor(X[:,:4000]).double(); y=torch.tensor(Y[:,:4000,0]).double()
    x=x-x.mean(1,keepdim=True); y=y-y.mean(1,keepdim=True); n=x.shape[1]
    Sxx=x.transpose(1,2)@x/n; Sxy=(x*y[...,None]).mean(1); Syy=(y**2).mean(1)
    r0=np.array([correct._hue_shift_row(a) for a in correct.HUE_SHIFT_ANGLES]); P=torch.tensor(r0[:,1:]/r0[:,:1],requires_grad=True)
    o=torch.optim.Adam([P],lr=.02)
    for _ in range(500):
        r=torch.cat([torch.ones(len(H),1).double(),H@P],1); c=(r*Sxy).sum(1); v=(r[:,None]@Sxx@r[...,None])[:,0,0]
        l=(Syy-c**2/v.clamp(min=1e-3)).clamp(min=1e-2).sqrt().mean()+.05*((P[2:]-2*P[1:-1]+P[:-2])**2).sum()
        o.zero_grad(); l.backward(); o.step()
    return P.detach().numpy()

def mix(X,mr,P):
    r=np.c_[np.ones(len(mr)),hats(mr)@P]; r/=np.maximum(r.sum(1,keepdims=True),.5)
    m=X.astype(float).copy(); m[...,0]=np.clip((m*r[:,None]).sum(-1),0,255); return m

def features(X,m,kind):
    pc=lambda a,q:np.percentile(a,q,axis=1).transpose(1,0,2).reshape(len(a),-1)/255
    if kind=="base": return np.c_[pc(X,[.4,50,99.9]),X.mean(1)/255]
    Q=[.4,5,25,50,75,95,99.9]
    if kind=="pct": return pc(X,Q)                          # 21: input percentiles
    if kind=="pctmix": return np.c_[pc(X,Q),pc(m[...,:1],Q)]  # 28: and the rebuilt red's
    if kind=="pct5": return pc(X,[.4,10,50,90,99.9])        # 15
    f=[pc(X,[.4,5,25,50,75,95,99.9]),pc(m[...,:1],[.4,5,25,50,75,95,99.9]),X.mean(1)/255,m.mean(1)/255,X.std(1)/255,m.std(1)/255]
    a=m-m.mean(1,keepdims=True); s=m.std(1)+1
    f.append(np.stack([(a[...,i]*a[...,j]).mean(1)/s[:,i]/s[:,j] for i,j in((0,1),(0,2),(1,2))],1))
    f.append(np.log((X.mean(1)+2)/255)); return np.hstack(f)

def anchors(m,param):
    if param=="lvl": lo,hi=np.percentile(m,[.4,99.9],axis=1); return lo,np.maximum(hi-lo,1)
    return m.mean(1),np.maximum(m.std(1),1)

def predict(net,F,m,a,b,param):
    o=net(F); p,q=o[:,:3],o[:,3:]
    g=(q-p if param=="lvl" else q).clamp(min=.02)*255/b
    return ((m-a[:,None])*g[:,None]+255*p[:,None]).clamp(0,255)

def train(F,m,Y,a,b,param,model,seed,steps=700):
    torch.manual_seed(seed); k=F.shape[1]; w=int(model[3:] or 32) if model!='lin' else 0
    out=torch.nn.Linear(k if model=="lin" else w,6)
    net=out if model=="lin" else torch.nn.Sequential(torch.nn.Linear(k,w),torch.nn.GELU(),torch.nn.Dropout(.1),out)
    net=net.double()
    with torch.no_grad(): out.weight.mul_(.05); out.bias.copy_(torch.tensor([0.,0,0,1,1,1] if param=="lvl" else [.4,.45,.45,.22,.22,.22]))
    opt=torch.optim.AdamW(net.parameters(),lr=.01,weight_decay=.03 if model=="lin" else .1); sch=torch.optim.lr_scheduler.CosineAnnealingLR(opt,steps)
    rng=np.random.default_rng(seed); n=1200
    for _ in range(steps):
        i=torch.tensor(rng.choice(len(F),min(64,len(F)),replace=False)); j=int(rng.integers(0,m.shape[1]-n))
        e=((predict(net,F[i],m[i,j:j+n],a[i],b[i],param)-Y[i,j:j+n])**2).mean((1,2)).add(.1).sqrt().mean()
        opt.zero_grad(); e.backward(); opt.step(); sch.step()
    return net.eval()

if __name__=="__main__":
    z=np.load(sys.argv[1]); out,param,kind,model,frac=sys.argv[2],*sys.argv[3:6],float(sys.argv[6])
    X,Y,mr=z["x"][:,:8000],z["y"][:,:8000].astype(float),z["mr"]; dv,f=split(z["names"]); T=torch.tensor
    P=fit_row(X[f>=0],Y[f>=0],mr[f>=0]); m=mix(X,mr,P); F=features(X.astype(float),m,kind); a,b=anchors(m,param)
    m,Yt,a,b=T(m),T(Y),T(a),T(b); e=np.zeros(len(mr)); hi=np.zeros(len(mr))
    for k in (0,1,2,3,4,-1):
        tr=np.where((f>=0)&(f!=k))[0]; te=np.where(f==k)[0]
        if frac<1: u=np.unique(dv[tr]); u=np.random.default_rng(k+9).choice(u,round(len(u)*frac),replace=False); tr=tr[np.isin(dv[tr],u)]
        mu,sd=F[tr].mean(0),F[tr].std(0)+1e-3; Z=T(np.clip((F-mu)/sd,-4,4))
        nets=[train(Z[tr],m[tr],Yt[tr],a[tr],b[tr],param,model,s) for s in range(1 if model=="lin" else 3)]
        with torch.no_grad():
            avg=lambda q:sum(n(q) for n in nets)/len(nets)
            o=predict(avg,Z[te],m[te],a[te],b[te],param); e[te]=((o-Yt[te])**2).mean((1,2)).sqrt().numpy(); hi[te]=(o>=254.5).double().mean((1,2)).numpy()
    np.savez(f"{out}/{param}_{kind}_{model}_{frac}.npz",e=e,f=f,hi=hi,P=P,n=len(mr))
