# DES sensitivity to a crowd multiplier k on the robot's ward-to-ward leg (1.5 min mean) and return leg (3 min mean).
# Same model as sim.py (assumed parameters), common random numbers across k. Evidence tag [S].
import numpy as np, json
W=4; LAM_W=8/60.0; SHIFT=480.0
def lognorm(rng,mean,sig,size=1):
    mu=np.log(mean)-sig**2/2; return rng.lognormal(mu,sig,size)
def gen(rng):
    ts=[];ws=[]
    for w in range(W):
        n=rng.poisson(LAM_W*SHIFT); t=np.sort(rng.uniform(0,SHIFT,n)); ts.append(t); ws.append(np.full(n,w))
    t=np.concatenate(ts); w=np.concatenate(ws); o=np.argsort(t,kind='stable'); return t[o],w[o]
def natsume(rng,t,w,Td,k,pfault=0.02,cap=12):
    lab=np.full(len(t),np.nan); rem=np.ones(len(t),bool); j=0; ret=0.0
    while rem.any() and j<3000:
        start=max(j*Td,ret); j+=1
        if rng.random()<pfault: ret=start; continue
        free=cap; clock=start; got=[]
        for wd in range(W):
            clock+=lognorm(rng,1.5*k,0.25)[0]
            idx=np.where(rem&(w==wd)&(t<=clock))[0][:free]
            if len(idx): free-=len(idx); rem[idx]=False; got.extend(idx.tolist())
        arrive=clock+lognorm(rng,3.0*k,0.25)[0]
        lab[got]=arrive; ret=arrive+1.0
    return lab
R=2000; ks=[1.0,1.2,1.5,2.0,2.5,3.2]; out={}
for Td in (10,15,20):
    for k in ks:
        rng=np.random.default_rng(20261111+Td)      # same stream start for every k (common random numbers for arrivals)
        means=[]; allt=[]; unserved=0
        for r in range(R):
            t,w=gen(rng)
            if len(t)==0: continue
            lab=natsume(rng,t,w,Td,k); d=lab-t
            unserved+=int(np.isnan(d).sum()); d=d[~np.isnan(d)]
            means.append(d.mean()); allt.append(d)
        a=np.array(means); tl=np.concatenate(allt)
        out[f'Td{Td}_k{k}']=dict(Td=Td,k=k,mean=float(a.mean()),ci=float(1.96*a.std(ddof=1)/np.sqrt(len(a))),p50=float(np.percentile(tl,50)),p95=float(np.percentile(tl,95)),le12=float((tl<=12).mean()),unserved=unserved)
        print(Td,k,{x:round(v,2) for x,v in out[f'Td{Td}_k{k}'].items()},flush=True)
json.dump(out,open('../results/des/des_scale.json','w'),indent=1)
