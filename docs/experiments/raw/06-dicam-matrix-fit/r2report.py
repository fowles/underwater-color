import sys,glob,numpy as np
for p in sorted(glob.glob(sys.argv[1]+"/*.npz")):
    d=np.load(p); s=lambda q:f"{np.median(d['e'][q]):5.1f} p90 {np.percentile(d['e'][q],90):5.1f}"
    print(f"{p.split('/')[-1][:-4]:22} search {s(d['f']>=0)}  clipped hi {d['hi'][d['f']>=0].mean():.1%}"+(f"   LOCKED {s(d['f']<0)}" if len(sys.argv)>2 else ""))
