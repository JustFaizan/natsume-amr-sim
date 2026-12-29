import numpy as np, json
src=open('sim.py').read().split('res={}')[0].replace("R=int(sys.argv[1]) if len(sys.argv)>1 else 10000","R=1000")
exec(src)
out={}
for lam in [4,8,12]:
    LAM_W=lam/60.0
    for pf in [0.0,0.02,0.10]:
        for Td in [10,15,20]:
            m=[];fr=[]
            for r in range(R):
                t,w=gen(); lab=natsume(t,w,Td,pfault=pf); d=lab-t
                m.append(d.mean()); fr.append((d>12).mean())
            out[f"{lam}|{pf}|{Td}"]=(float(np.mean(m)),float(np.mean(fr)))
json.dump(out,open('../results/des/sens.json','w'))
for k,v in out.items(): print(k,[round(x,3) for x in v])
