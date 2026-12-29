import numpy as np, json
rng=np.random.default_rng(20261111)
import sys
R=int(sys.argv[1]) if len(sys.argv)>1 else 10000; SHIFT=480.0
W=4; LAM_W=8/60.0   # tubes/min/ward  (assumed)
MU=40/60.0          # analyzer tubes/min (assumed)
def lognorm(mean,sig,size):
    mu=np.log(mean)-sig**2/2
    return rng.lognormal(mu,sig,size)
def gen():
    ts=[];ws=[]
    for w in range(W):
        n=rng.poisson(LAM_W*SHIFT)
        t=np.sort(rng.uniform(0,SHIFT,n)); ts.append(t); ws.append(np.full(n,w))
    t=np.concatenate(ts); w=np.concatenate(ws); o=np.argsort(t,kind='stable')
    return t[o],w[o]
def analyzer(arr):
    o=np.argsort(arr); a=arr[o]; s=rng.exponential(1/MU,len(a))
    start=np.empty(len(a)); fin=0.0
    for i in range(len(a)):
        st=max(a[i],fin); start[i]=st; fin=st+s[i]
    wq=np.empty(len(a)); wq[o]=start-a
    return wq
def manual(t,w,N):
    lab=np.empty(len(t))
    for k in range(W):
        idx=np.where(w==k)[0]
        for g in range(0,len(idx),N):
            grp=idx[g:g+N]
            disp=t[grp[-1]] if len(grp)==N else SHIFT  # end-of-shift sweep for partial batch
            lab[grp]=disp+rng.exponential(5.0)+lognorm(8.0,0.4,1)[0]
    return lab
def pts(t,w):
    return t+lognorm(2.0,0.3,len(t))
def natsume(t,w,Td,pfault=0.02,cap=12,leg=1.5,back=3.0):
    lab=np.full(len(t),np.nan); remaining=np.ones(len(t),bool); k=0; ret=0.0
    while remaining.any() and k<3000:
        start=max(k*Td,ret); k+=1
        if rng.random()<pfault: ret=start; continue
        free=cap; clock=start; got=[]
        for wd in range(W):
            clock+=lognorm(leg,0.25,1)[0]
            idx=np.where(remaining&(w==wd)&(t<=clock))[0][:free]
            if len(idx): free-=len(idx); remaining[idx]=False; got.extend(idx.tolist())
        arrive=clock+lognorm(back,0.25,1)[0]
        lab[got]=arrive; ret=arrive+1.0
    return lab
res={}
pol=['Manual N=10','Manual N=20','PTS','NATSUME Td=10','NATSUME Td=15','NATSUME Td=20']
D1={p:[] for p in pol}; D2={p:[] for p in pol}; ALL1={p:[] for p in pol}
over={p:[] for p in pol}
for r in range(R):
    t,w=gen()
    if len(t)==0: continue
    for p in pol:
        if p=='Manual N=10': lab=manual(t,w,10)
        elif p=='Manual N=20': lab=manual(t,w,20)
        elif p=='PTS': lab=pts(t,w)
        else:
            Td=int(p.split('=')[1]); lab=natsume(t,w,Td)
        d1=lab-t; wq=analyzer(lab)
        D1[p].append(d1.mean()); D2[p].append(wq.mean())
        if r<2000: ALL1[p].append(d1)   # tube-level sample from first 2000 runs
rec={}
for p in pol:
    a=np.array(D1[p]); b=np.array(D2[p]); tl=np.concatenate(ALL1[p])
    rec[p]=dict(mean=a.mean(),ci=1.96*a.std(ddof=1)/np.sqrt(len(a)),
      p50=float(np.percentile(tl,50)),p95=float(np.percentile(tl,95)),p99=float(np.percentile(tl,99)),
      frac_le_12=float((tl<=12).mean()), an_wait=b.mean(), tubes=int(len(tl)))
json.dump(rec,open('../results/des/des.json','w'),indent=1)
np.savez('../results/des/des_tl.npz',**{p.replace(' ','_').replace('=','').replace('.',''):np.concatenate(ALL1[p]) for p in pol})
for p in pol: print(p,{k:round(v,2) for k,v in rec[p].items()})
