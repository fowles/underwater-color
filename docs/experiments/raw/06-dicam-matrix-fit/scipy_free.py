# SPDX-License-Identifier: MIT
"""The fitted network in numpy."""
import numpy as np
from math import erf
from underwater_color import correct
Q=[.4,5,25,50,75,95,99.9]; ERF=np.vectorize(erf)
def net_levels(x,M,k,P):
    fl=x.reshape(-1,3).astype(float); kn=np.array(correct.HUE_SHIFT_MEAN_RED); mr=fl[:,0].mean()
    r=np.array([1,np.interp(mr,kn,P[:,0]),np.interp(mr,kn,P[:,1])]); r/=max(r.sum(),.5); m=fl.copy(); m[:,0]=np.clip(fl@r,0,255)
    F=np.r_[np.percentile(fl,Q,axis=0).ravel(),np.percentile(m[:,0],Q)]/255; z=np.clip((F-M[f"mu{k}"])/M[f"sd{k}"],-4,4)
    w=lambda n:M[f"w{k}_0_{n}"]; h=w("0.weight")@z+w("0.bias"); h=h*.5*(1+ERF(h/2**.5)); o=(w("3.weight")@h+w("3.bias"))*255; return o[:3],o[3:],m
