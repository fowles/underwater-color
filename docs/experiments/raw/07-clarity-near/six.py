"""How visibly do the six stretch x clarity versions differ? argv: scratch dir."""
import sys; S=sys.argv[1]; sys.path[:0]=["docs/methods/figures",S+"/exp"]
import io, itertools, numpy as np, cv2
from pathlib import Path
from multiprocessing import Pool
from PIL import Image
import hue_shift_adaptive as h
from underwater_color import correct
from underwater_color._imageio import open_image
V=["full","full+clarity","full+near","adaptive","adaptive+clarity","adaptive+near"]; PAIRS=list(itertools.combinations(range(6),2))
plain_exact=correct._hue_shift_exact
def adaptive_exact(arr):
    m=h.rebuilt(arr); bk,w=h.levels(np.percentile(arr.reshape(-1,3),h.STATS_PCT,axis=0),np.percentile(m[...,0],h.STATS_PCT)); lo,hi=correct._percentile_bounds(m,.4,99.9)
    return np.clip(h.roll_off(bk+(m-lo)*(w-bk)/(hi-lo)),0,255).astype(np.float32)
def six(x):
    out=[]
    for f in(plain_exact,adaptive_exact):
        e=f(x); correct._hue_shift_exact=lambda a,e=e:e
        out+=[h.as_uint8(e),correct.hue_shift_clarity(x),correct.hue_shift_clarity_near(x)]
    correct._hue_shift_exact=plain_exact; return out
def lab(a):  # halved (512 px): what the eye averages at normal viewing distance
    s=512/max(a.shape[:2]); a=cv2.resize(a.astype(np.float32)/255,None,fx=s,fy=s,interpolation=cv2.INTER_AREA); return cv2.cvtColor(a,cv2.COLOR_RGB2LAB)
def de00(p,q):
    L1,a1,b1=np.moveaxis(p.astype(float),2,0); L2,a2,b2=np.moveaxis(q.astype(float),2,0)
    C=(np.hypot(a1,b1)+np.hypot(a2,b2))/2; G=.5*(1-np.sqrt(C**7/(C**7+25**7))); a1=a1*(1+G); a2=a2*(1+G); C1,C2=np.hypot(a1,b1),np.hypot(a2,b2)
    h1,h2=np.degrees(np.arctan2(b1,a1))%360,np.degrees(np.arctan2(b2,a2))%360; d=h2-h1; d=np.where(d>180,d-360,np.where(d<-180,d+360,d)); d=np.where(C1*C2==0,0,d)
    dH=2*np.sqrt(C1*C2)*np.sin(np.radians(d/2)); Lm=(L1+L2)/2; Cm=(C1+C2)/2; s=h1+h2; hm=np.where(C1*C2==0,s,np.where(abs(h1-h2)<=180,s/2,np.where(s<360,(s+360)/2,(s-360)/2)))
    r=np.radians; T=1-.17*np.cos(r(hm-30))+.24*np.cos(r(2*hm))+.32*np.cos(r(3*hm+6))-.2*np.cos(r(4*hm-63))
    SL=1+.015*(Lm-50)**2/np.sqrt(20+(Lm-50)**2); SC=1+.045*Cm; SH=1+.015*Cm*T; RT=-2*np.sqrt(Cm**7/(Cm**7+25**7))*np.sin(r(60*np.exp(-((hm-275)/25)**2)))
    x,y,z=(L2-L1)/SL,(C2-C1)/SC,dH/SH; return np.sqrt(np.maximum(x*x+y*y+z*z+RT*y*z,0))
def score(d): return [d.mean(),(d>2).mean(),np.percentile(d,95)]
def one(a):
    n,p,full=a; cv2.setNumThreads(1)
    x=np.asarray(open_image(p).convert("RGB")) if full else np.load(p)["x"]
    im=six(x); L=[lab(i) for i in im]; r=[score(de00(L[i],L[j])) for i,j in PAIRS]
    b=io.BytesIO(); Image.fromarray(im[1]).save(b,"WEBP",quality=80); r.append(score(de00(L[1],lab(np.asarray(Image.open(b).convert("RGB"))))))
    # is clarity the same edit on both stretches?
    c=[L[k+1][...,0]-L[k][...,0] for k in(0,3)]; n2=[L[k+2][...,0]-L[k][...,0] for k in(0,3)]
    sp=[np.percentile(l[...,0],[5,95]) for l in L]
    return r,[np.corrcoef(c[0].ravel(),c[1].ravel())[0,1],np.abs(c[0]).mean(),np.abs(c[1]).mean(),np.abs(n2[0]).mean(),np.abs(n2[1]).mean(),*[q[1]-q[0] for q in sp],x[...,0].mean()]
def paths():
    d={}
    for c in("cache","cache_more"):
        for p in Path(S,c).glob("*.npz"): d.setdefault(p.stem,p)
    return d
def report(R,E,t):
    print(f"\n{t}: n={len(R)}\npair | median mean-dE | median % of frame dE>2 | photos with >10% of frame dE>2 | >25%")
    for k,(i,j) in enumerate(PAIRS+[("site WebP","")]): 
        nm=f"{V[i]} vs {V[j]}" if j!="" else i; a=R[:,k]; print(f"{nm:38s} {np.median(a[:,0]):5.2f} {np.median(a[:,1]):6.1%} {(a[:,1]>.1).mean():6.0%} {(a[:,1]>.25).mean():6.0%}")
    print("clarity edit, full vs adaptive: correlation",np.median(E[:,0]).round(2),"| mean |dL| clarity full/adaptive",np.median(E[:,1:3],0).round(2),"near",np.median(E[:,3:5],0).round(2)); print("L contrast p5-p95",dict(zip(V,np.median(E[:,5:11],0).round(1))))
if __name__=="__main__":
    # CIEDE2000 check against Sharma's published pairs 1 and 7
    t=lambda *v:np.array(v,float).reshape(1,1,3); assert abs(de00(t(50,2.6772,-79.7751),t(50,0,-82.7485))[0,0]-2.0425)<1e-4 and abs(de00(t(50,0,0),t(50,-1,2))[0,0]-2.3669)<1e-4
    P=paths(); N=sorted(P)
    with Pool(12) as p: o=p.map(one,[(n,P[n],0) for n in N],chunksize=8)
    R=np.array([a for a,_ in o]); E=np.array([b for _,b in o]); np.savez(S+"/six.npz",names=N,R=R,E=E); report(R,E,"all photos, 1024 px")
    ph=Path.home()/"dev/mfk-pics/photos"; c=[n for n in np.random.default_rng(1).permutation(N) if (ph/n.split("__")[0]/(n.split("__")[1]+".webp")).exists()][:36]
    with Pool(6) as p: o=p.map(one,[(n,ph/n.split("__")[0]/(n.split("__")[1]+".webp"),1) for n in c],chunksize=1)
    ix=[N.index(n) for n in c]; report(np.array([a for a,_ in o]),np.array([b for _,b in o]),"36 random, full size"); report(R[ix],E[ix],"same 36, 1024 px")
