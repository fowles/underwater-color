import json,sys,numpy as np,torch
from closed_form import forward,hats
S=sys.argv[1]; z=np.load(S+"/pack.npz"); mr=z["mr"]; dv=np.array([n.split("__")[0] for n in z["names"]]); X=torch.tensor(z["x"]).double(); F=torch.tensor(z["f"]); H=torch.tensor(hats(mr))
dp=z["dp"].astype(float); has=z["hasdp"]; ud=np.unique(dv); rng=np.random.default_rng(0)
bins=[(0,256),(0,10),(10,30),(30,60),(60,100),(100,256)]; E={}; O={}
for m in "current angle levels row full levels_stats angle_stats row_stats full_stats rowpred rowpred_stats".split():
    e=np.zeros(len(mr)); o=np.zeros((len(mr),4000,3))
    for f in range(5):
        d=json.load(open(f"{S}/cf/{m}_{f}.json")); i=torch.tensor(d["idx"]); e[d["idx"]]=d["rmse"]
        P={k:torch.tensor(v).double() for k,v in d["P"].items()}
        with torch.no_grad(): o[d["idx"]]=forward(P,X[i],H[i],F[i])[:,:4000].numpy()
    E[m]=e; O[m]=o
idx=[np.where(dv==d)[0] for d in ud]; boots=[np.concatenate([idx[j] for j in rng.integers(0,len(ud),len(ud))]) for _ in range(2000)]
raw=z["y"][:,:4000].astype(float)
print("raw DICAM vs Dive+ median",round(np.median(np.sqrt(((raw-dp[:,:4000])**2).mean((1,2)))[has]),1),"n",has.sum())
for m,e in E.items():
    ci=np.percentile([np.median(e[b])-np.median(E["current"][b]) for b in boots],[2.5,97.5])
    q=np.sqrt(((O[m]-dp[:,:4000])**2).mean((1,2)))[has]
    clip=(O[m]>=254.5).mean(); 
    print(f"{m:13}"+"".join(f"{np.median(e[(mr>=a)&(mr<b)]):6.1f}" for a,b in bins),f" p90 {np.percentile(e,90):.1f} d-median CI [{ci[0]:.1f},{ci[1]:.1f}] beats current {np.mean(e<E['current']-1e-9):.0%} | to Dive+ {np.median(q):.1f} | mean out RGB {O[m].mean((0,1)).round(0)} luma {(O[m]@[.299,.587,.114]).mean():.0f}")
print("raw DICAM mean RGB",raw.mean((0,1)).round(0)," input",z["x"].mean((0,1)).round(0))
yp=np.percentile(z["y"],[.4,50,99.9],axis=1); print("raw DICAM output p.4/50/99.9: median, IQR over photos"); print(np.median(yp,1).round(0)); print((np.percentile(yp,75,1)-np.percentile(yp,25,1)).round(0))
n="1 loR loG loB mdR mdG mdB hiR hiG hiB meanR meanG meanB".split()
for m in ("levels_stats","full_stats"):
    P=json.load(open(f"{S}/cf/{m}_-1.json"))["P"]; print(m,{k:v for k,v in P.items() if k!="levw"}); print(" "*8,*[f"{k:>6}" for k in n])
    for k,r in zip("outlo_R outlo_G outlo_B outhi_R outhi_G outhi_B".split(),P["levw"]): print(f"{k:8}",*[f"{v:6.2f}" for v in r])
