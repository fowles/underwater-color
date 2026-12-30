"""python3 blindread.py SCRATCH 'picks ... set ...' -> tally"""
import sys,json,re; from math import comb
K=json.load(open(sys.argv[1]+"/blind/key.json")); p,c=re.search(r"picks ([LR=]{20}) set ([0-9a-f]{10})",sys.argv[2]).groups(); b=int(c,16)^0x9d3a6c51e7
T={}
for i,(v,k) in enumerate(zip(p,K)):
    q=b>>2*(19-i)&3; assert (q>>1,q&1)==(k["adaptive_left"],int(k["group"]=="open")); w="tie" if v=="=" else "adaptive" if (v=="L")==bool(q>>1) else "hue-shift"
    for g in("all",k["group"]): T.setdefault(g,{}).setdefault(w,[]).append(k["name"])
for g,t in T.items():
    a,h=(len(t.get(x,[])) for x in("adaptive","hue-shift")); n=a+h; print(g,{x:len(y) for x,y in t.items()},"one-sided p that adaptive wins",round(sum(comb(n,j) for j in range(a,n+1))/2**n,3) if n else None)
