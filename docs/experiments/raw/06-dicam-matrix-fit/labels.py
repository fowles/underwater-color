import json,sys,numpy as np
from multiprocessing import Pool
from pathlib import Path
from PIL import Image
L=[json.loads(l) for l in open(sys.argv[1])]
L=[r for r in L if "hue-shift" in r["shown"]]
def mr(r):
    p=Path("photos")/r["dive_slug"]/(r["stem"]+".webp")
    if not p.exists(): return None
    im=Image.open(p).convert("RGB"); im.thumbnail((512,512)); return float(np.asarray(im)[...,0].mean())
if __name__=="__main__":
    with Pool(8) as p: v=p.map(mr,L)
    print("records",len(L),"missing photo",sum(x is None for x in v))
    for a,b in [(0,256),(0,10),(10,30),(30,60),(60,256),(30,256)]:
        s=[r for r,x in zip(L,v) if x is not None and a<=x<b]; ap=lambda m:sum(m in r["approved"] for r in s)
        d=sum("dicam" in r["approved"] and "hue-shift" not in r["approved"] for r in s); h=sum("hue-shift" in r["approved"] and "dicam" not in r["approved"] for r in s)
        print(f"mean red {a}-{b}: n={len(s)} dicam {ap('dicam')} hue-shift {ap('hue-shift')} clarity {ap('hue-shift-clarity')} | only dicam {d}, only hue-shift {h} | favorites dicam {sum(r['favorite']=='dicam' for r in s)} hue-shift {sum(r['favorite']=='hue-shift' for r in s)}")
