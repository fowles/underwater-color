import sys, numpy as np
from closed_form import load
ps,x,y,mr,f,dp=load(sys.argv[1],20000)
np.savez(sys.argv[2],names=np.array([p.stem for p in ps]),x=x,y=y,mr=mr,f=f,dp=np.array([d if d is not None else np.zeros((20000,3),np.uint8) for d in dp]),hasdp=np.array([d is not None for d in dp]))
