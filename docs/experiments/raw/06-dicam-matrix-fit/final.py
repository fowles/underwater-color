# SPDX-License-Identifier: MIT
"""argv: prep.npz outdir feats model nseeds fraction [steps]. Cross-validates on the
search dives and also predicts the locked ones (reported only on request)."""
import sys,numpy as np,torch
from round2 import train,predict
torch.set_num_threads(1)
z=np.load(sys.argv[1]); out,kind,model,ns,frac=sys.argv[2],sys.argv[3],sys.argv[4],int(sys.argv[5]),float(sys.argv[6]); steps=int(sys.argv[7]) if len(sys.argv)>7 else 1500
f,dv,F=z["f"],z["dv"],z[kind]; T=lambda q:torch.tensor(q).double(); a,b=T(z["a"]),T(z["b"]); m,Y=torch.tensor(z["m"]),torch.tensor(z["Y"]).float()
e=np.zeros(len(f)); hi=np.zeros(len(f)); save={}
for k in (0,1,2,3,4,-1):
    tr=np.where((f>=0)&(f!=k))[0]; te=np.where(f==k)[0]
    if frac<1: tr=np.random.default_rng(k+9).choice(tr,round(len(tr)*frac),replace=False)   # photos, not dives
    mu,sd=F[tr].mean(0),F[tr].std(0)+1e-3; Z=T(np.clip((F-mu)/sd,-4,4))
    nets=[train(Z[tr],m[tr].double(),Y[tr].double(),a[tr],b[tr],"lvl",model,s,steps) for s in range(ns)]
    with torch.no_grad():
        for t in torch.tensor(te).split(128):
            o=predict(lambda q:sum(n(q) for n in nets)/ns,Z[t],m[t].double(),a[t],b[t],"lvl"); e[t]=((o-Y[t])**2).mean((1,2)).sqrt().numpy(); hi[t]=(o>=254.5).double().mean((1,2)).numpy()
    save[f"mu{k}"],save[f"sd{k}"]=mu,sd
    for j,n in enumerate(nets):
        for q,v in n.state_dict().items(): save[f"w{k}_{j}_{q}"]=v.numpy()
np.savez(f"{out}/{kind}_{model}_x{ns}_{frac}_{steps}.npz",e=e,f=f,hi=hi,P=z["P"],**save)
