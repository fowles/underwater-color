"""Pick and render the blinded hue-shift vs adaptive pairs (both with clarity), full size -> 1500 px."""
import sys; S=sys.argv[1]; sys.path[:0]=["docs/methods/figures",S+"/exp"]
import json, re, numpy as np
from pathlib import Path
from multiprocessing import Pool
from PIL import Image
import hue_shift_adaptive as h
from scipy_free import net_levels
from underwater_color import correct
from underwater_color._imageio import open_image
Z=np.load(S+"/prep.npz"); M=np.load(S+"/r3/pctmix_mlp32_x1_1.0_2000.npz"); FO=dict(zip(Z["dv"].tolist(),Z["f"].tolist())); PH=Path.home()/"dev/mfk-pics/photos"
site=lambda n:re.sub(r"-\d+$","",n.split("__")[0][11:]); src=lambda n:PH/n.split("__")[0]/(n.split("__")[1]+".webp")
def seen():
    z=np.load(S+"/pack.npz"); names=z["names"]; dv=np.array([n.split("__")[0] for n in names]); r=np.random.default_rng(11)   # tall2.py
    out={str(names[int(r.choice(np.where(dv==u)[0]))]) for u in r.choice(np.unique(dv),40,replace=False)}
    import sixsheet as q; N,R,K=q.N,q.R,q.K                                                                                    # sixsheet.py
    ix=q.pick(np.argsort(-R[:,K[(1,2)],1]),8)+q.pick(np.argsort(-R[:,K[(0,3)],0]),4)+q.pick(np.random.default_rng(11).permutation(len(N)),4); out|={str(N[i]) for i in ix}
    P=sorted(q.P); d={n:float(np.load(q.P[n])["x"][...,0].mean()) for n in P}; mr=np.array([d[n] for n in P]); r=np.random.default_rng(5) # mixonly.py
    for l,k in((0,10),(10,30),(30,60),(60,100),(100,256)): out|={str(n) for n in r.choice(np.array(P)[(mr>=l)&(mr<k)],3,replace=False)}
    return out|{n for n in P if any(k in n for k in("c0b4d649f8a46851","8293803255eacaf1","f9fda79ab3e46c22"))}
def render(a):
    i,n=a; x=np.asarray(open_image(src(n)).convert("RGB")); keep=correct._hue_shift_exact
    b,w,m=net_levels(x,M,FO[n.split("__")[0]],Z["P"]); lo,hi=np.percentile(m,[.4,99.9],axis=0); v=h.roll_off(b+(m-lo)*(w-b)/np.maximum(hi-lo,1)); del m
    e=np.clip(v,0,255).astype(np.float32).reshape(x.shape); del v
    A=correct.hue_shift_clarity(x); correct._hue_shift_exact=lambda _:e; B=correct.hue_shift_clarity(x); correct._hue_shift_exact=keep
    for t,q in(("h",A),("a",B)):
        im=Image.fromarray(q); im.thumbnail((1500,1500),Image.LANCZOS); im.save(f"{S}/blind/{i:02d}{t}.webp",quality=88,method=6)
if __name__=="__main__":
    z=np.load(S+"/water.npz"); no=seen(); rng=np.random.default_rng(20261230); sites=set(); pick=[]
    for want,ok in((("open"),z["w"]>=.4),("any",np.ones(len(z["w"]),bool))):
        c=0
        for j in rng.permutation(np.where(ok)[0]):
            n=str(z["names"][j])
            if n in no or site(n) in sites or not src(n).exists(): continue
            sites.add(site(n)); pick.append(dict(name=n,group=want,water=round(float(z["w"][j]),2))); c+=1
            if c==10: break
    for g in(0,10):  # adaptive on the left for exactly half of each group
        for p,s in zip(pick[g:g+10],rng.permutation([1]*5+[0]*5)): p["adaptive_left"]=int(s)
    pick=[pick[i] for i in rng.permutation(20)]; json.dump(pick,open(S+"/blind/key.json","w"),indent=1)
    print(len(no),"seen photos excluded;",len(pick),"pairs; water in 'any' group",sorted(p["water"] for p in pick if p["group"]=="any"),"| locked dives:",sum(FO[p["name"].split("__")[0]]<0 for p in pick))
    with Pool(5) as p: p.map(render,[(i,q["name"]) for i,q in enumerate(pick)],chunksize=1)
