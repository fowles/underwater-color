import json,sys,numpy as np
S=sys.argv[1]; z=np.load(S+"/pack.npz"); mr=z["mr"]; bins=[(0,256),(0,10),(10,30),(30,60),(60,100),(100,256)]
E={}
for m in "current angle levels row row_levels full full_stats".split():
    e=np.zeros(len(mr))
    for f in range(5): d=json.load(open(f"{S}/cf/{m}_{f}.json")); e[d["idx"]]=d["rmse"]
    E[m]=e; ins=np.median(json.load(open(f"{S}/cf/{m}_-1.json"))["rmse"])
    print(f"{m:12}"+"".join(f"{np.median(e[(mr>=a)&(mr<b)]):7.1f} ({np.percentile(e[(mr>=a)&(mr<b)],90):4.1f})" for a,b in bins),f" better than current {np.mean(e<E['current']):.0%}  in-sample {ins:.1f}")
for m in ("angle","levels","row","row_levels","full"): print(m,json.load(open(f"{S}/cf/{m}_-1.json"))["P"])
