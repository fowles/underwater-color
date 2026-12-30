# SPDX-License-Identifier: MIT
"""argv: prep.npz model.npz figures_dir photos_dir cache_dir... : the one scoring on the locked dives, then the reference photos."""
import sys; sys.path.insert(0,sys.argv[3])
import numpy as np,cv2
from pathlib import Path
from scipy_free import net_levels
from underwater_color import correct,dicam
from underwater_color._imageio import open_image
import network,hue_shift_adaptive as r1
z=np.load(sys.argv[1]); M=np.load(sys.argv[2]); f,dv,mr=z["f"],z["dv"],z["mr"]
rm=lambda o,y:float(np.sqrt(((np.clip(o,0,255)-y)**2).mean()))
paths={}
for d in sys.argv[5:]:
    for p in Path(d).glob("*.npz"): paths.setdefault(p.stem,p)
def score(x,y,k,P=z["P"]):
    fl=x.reshape(-1,3); i=np.random.default_rng(2).choice(len(fl),20000); Y=y.reshape(-1,3)[i].astype(float)
    b,w,m=net_levels(x,M,k,P); lo,hi=np.percentile(m,[.4,99.9],axis=0); g=(w-b)/np.maximum(hi-lo,1); new=b+(m-lo)*g
    ideal=np.stack([np.c_[m[i,c],np.ones(len(i))]@np.linalg.lstsq(np.c_[m[i,c],np.ones(len(i))],Y[:,c],rcond=None)[0] for c in range(3)],1)
    return [rm(correct.hue_shift(x).reshape(-1,3)[i],Y),rm(r1.enhance(x).reshape(-1,3)[i],Y),rm(new[i],Y),rm(ideal,Y),(np.rint(new)>=255).mean(),(y==255).mean(),(correct.hue_shift(x)==255).mean()],b,w
def lockone(i):
    d=np.load(paths[str(z["names"][i])]); return score(d["x"],d["y"],-1)[0]
if __name__=="__main__":
    from multiprocessing import Pool
    L=np.where(f<0)[0]
    with Pool(8) as p: E=np.array(p.map(lockone,L,chunksize=8))
    q=mr[L]; print(f"LOCKED n={len(L)} dives={len(set(dv[L]))}  median (p90); by mean red")
    B=[(0,256),(0,10),(10,30),(30,60),(60,100),(100,256)]; print(" "*20,*[f"{f'{l}-{h}: n={((q>=l)&(q<h)).sum()}':>15}" for l,h in B])
    for j,n in enumerate(["hue-shift","adaptive round 1","adaptive round 2","ideal levels"]): print(f"{n:20}",*[f"{np.median(E[(q>=l)&(q<h),j]):7.1f} ({np.percentile(E[(q>=l)&(q<h),j],90):4.1f})" if ((q>=l)&(q<h)).any() else " "*15 for l,h in B])
    print("beats hue-shift",f"{(E[:,2]<E[:,0]).mean():.0%}","beats round 1",f"{(E[:,2]<E[:,1]).mean():.0%}","clipped at 255: round 2, DICAM, hue-shift",E[:,4:].mean(0).round(4))
    u=np.unique(dv[L]); rng=np.random.default_rng(0); ix=[np.where(dv[L]==d)[0] for d in u]; bs=[np.concatenate([ix[j] for j in rng.integers(0,len(u),len(u))]) for _ in range(2000)]
    for c,n in((0,"hue-shift"),(1,"round 1")): print("change in median vs",n,np.percentile([np.median(E[s,2])-np.median(E[s,c]) for s in bs],[2.5,97.5]).round(1))
    P=Path(sys.argv[4]); alld=[str(d) for d in dv]
    for n,p in (("trunkfish",next(P.glob("202?-10-24-playa-lagun/c0b4d649f8a46851.webp"))),("filefish",P/"2024-11-12-red-slave/8293803255eacaf1.webp"),("eagle-ray",P/"2024-07-09-candyland/f9fda79ab3e46c22.webp")):
        s,y,_=network.run(np.asarray(open_image(p).convert("RGB"))); x=np.rint(s*255).astype(np.uint8); k=int(f[alld.index(p.parent.name)]); e,b,w=score(x,np.rint(y*255).astype(np.uint8),k)
        print(n,"fold",k,"| hue-shift, r1, r2, ideal",np.round(e[:4],1),"| levels",b.round(),w.round(),"| clipped r2 / DICAM / hs",np.round(e[4:],3), "in data",f"{p.parent.name}__{p.stem}" in set(z["names"]))
