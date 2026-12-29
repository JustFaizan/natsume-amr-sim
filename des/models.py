import numpy as np, json
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
from scipy.integrate import solve_ivp
plt.rcParams.update({'font.family':'DejaVu Sans','font.size':8,'axes.spines.top':False,'axes.spines.right':False,
 'axes.grid':True,'grid.alpha':.25,'figure.dpi':200,'axes.titlesize':8.5,'axes.titleweight':'bold'})
C=['#1f5f8b','#d1495b','#2a9d8f','#e9a03b','#6a4c93','#555555']
out={}
# ---------- DES figures
des=json.load(open('../results/des/des.json')); tl=np.load('../results/des/des_tl.npz')
pol=list(des.keys()); keys=[p.replace(' ','_').replace('=','').replace('.','') for p in pol]
fig,ax=plt.subplots(1,2,figsize=(7.2,2.7))
for k,p,c in zip(keys,pol,C):
    x=np.sort(tl[k][::7]); y=np.arange(1,len(x)+1)/len(x); ax[0].plot(x,y,color=c,lw=1.3,label=p)
ax[0].axvline(12,color='k',ls='--',lw=.8); ax[0].text(13,.05,'12 min target [T]',fontsize=7)
ax[0].set_xlim(0,180); ax[0].set_xlabel('Ward-to-laboratory delay per tube (min)'); ax[0].set_ylabel('Empirical CDF')
ax[0].set_title('(a) Specimen dwell distribution [S]'); ax[0].legend(fontsize=6.3,frameon=False,loc='lower right')
m=[des[p]['mean'] for p in pol]; e=[des[p]['ci'] for p in pol]; p95=[des[p]['p95'] for p in pol]
xx=np.arange(len(pol)); ax[1].bar(xx-.18,m,.36,yerr=e,color=C[0],label='mean'); ax[1].bar(xx+.18,p95,.36,color=C[3],label='95th percentile')
ax[1].set_xticks(xx); ax[1].set_xticklabels([p.replace('NATSUME','NATS.').replace(' ','\n',1) for p in pol],fontsize=6.3)
ax[1].set_ylabel('Delay (min)'); ax[1].set_title('(b) Mean and P95 over 10,000 shifts [S]'); ax[1].legend(fontsize=6.5,frameon=False)
plt.tight_layout(); plt.savefig('../figures/des.png',dpi=220); plt.close()
sens=json.load(open('../results/des/sens.json'))
fig,ax=plt.subplots(1,3,figsize=(7.2,2.3),sharey=True)
for a,Td in zip(ax,[10,15,20]):
    M=np.array([[sens[f"{l}|{pf}|{Td}"][0] for pf in [0.0,0.02,0.10]] for l in [4,8,12]])
    im=a.imshow(np.minimum(M,60),cmap='YlOrRd',vmin=5,vmax=60,origin='lower',aspect='auto')
    for i in range(3):
        for j in range(3): a.text(j,i,f"{M[i,j]:.1f}",ha='center',va='center',fontsize=7)
    a.set_xticks(range(3)); a.set_xticklabels(['0','2','10']); a.set_title(f'$T_d$ = {Td} min'); a.set_xlabel('Skipped-cycle probability (%)'); a.grid(False)
ax[0].set_yticks(range(3)); ax[0].set_yticklabels(['4','8','12']); ax[0].set_ylabel('Tubes/h per ward')
plt.tight_layout(); plt.savefig('../figures/sens.png',dpi=220); plt.close()
# ---------- stability
g=9.81; b=.20; h=.45
def atip(b,h,phi=0): return g*(b*np.cos(phi)-h*np.sin(phi))/(h*np.cos(phi)+b*np.sin(phi))
phi=np.deg2rad(np.linspace(0,6,50)); hs=[.45,.55,.65]
fig,ax=plt.subplots(1,3,figsize=(7.2,2.5))
for hh,c in zip(hs,C): ax[0].plot(np.rad2deg(phi),[atip(b,hh,p) for p in phi],color=c,label=f'$h_{{CG}}$={hh} m')
ax[0].axhline(.6,color='k',ls='--',lw=.8); ax[0].set_xlabel('Lateral cross-slope (deg)'); ax[0].set_ylabel('$a_{tip}$ (m/s²)'); ax[0].legend(fontsize=6.5,frameon=False)
ax[0].set_title('(a) Tip-over threshold [A]'); ax[0].text(.2,.9,'$a_{safe}$ = 0.6',fontsize=7)
v=np.linspace(0,1,100); Rmin=v**2/.6
ax[1].plot(v,np.where(v>0,Rmin,0),color=C[0]); ax[1].fill_between(v,Rmin,3,color=C[0],alpha=.12)
ax[1].set_ylim(0,2); ax[1].set_xlabel('Speed $v$ (m/s)'); ax[1].set_ylabel('Min. turn radius $R$ (m)'); ax[1].set_title('(b) Admissible turns at $a_x=0$ [A]')
ax[1].text(.35,1.1,'admissible',fontsize=7)
mus=[.3,.5,.7]; a_b=4.0; v=np.linspace(.2,1.2,50); tl_=.3
for mu,c in zip(mus,C):
    ae=min(a_b,mu*g); ax[2].plot(v,v*tl_+v**2/(2*ae),color=c,label=f'e-stop, $\\mu$={mu}')
ax[2].plot(v,v*tl_+v**2/(2*.6),color='k',ls='--',label='controlled, $a$=0.6'); ax[2].set_xlabel('Speed $v$ (m/s)'); ax[2].set_ylabel('$d_{stop}$ (m)')
ax[2].set_title('(c) Stopping distance [A]'); ax[2].legend(fontsize=6,frameon=False)
plt.tight_layout(); plt.savefig('../figures/stab.png',dpi=220); plt.close()
st=dict(atip0=atip(b,h),atip_slope=atip(b,h,np.deg2rad(4.76)),atip_h65=atip(b,.65),atip_h65_slope=atip(b,.65,np.deg2rad(4.76)))
st['DRI']=.6/st['atip0']; st['DRI_slope']=.6/st['atip_slope']; st['DRI_worst']=.6/st['atip_h65_slope']
st['stop']={f"{mu}|{vv}|{pth}":vv*tt+vv**2/(2*min(a_b,mu*g)) for mu in mus for vv in (.6,1.0) for pth,tt in (('hw',.15),('sw',.3))}
st['ctrl']={vv:vv*.3+vv**2/1.2 for vv in (.6,1.0)}
out['stab']=st
# ---------- thermal
Sm=15.4/300; Rm=(300-68)/300*15.4/6; K=(300-68)/(2*300*68)*15.4*6
def tec(I,Tc,Th): 
    Q=Sm*I*Tc-.5*I**2*Rm-K*(Th-Tc); P=Sm*I*(Th-Tc)+I**2*Rm; return Q,P
Cb=2200.; tk=.0; 
def Rins(t_mm,A=.25,k=.03): return (t_mm/1000)/(k*A)
def Teq(Tamb,I,t_mm=20,dhs=8,dc=2):
    from scipy.optimize import brentq
    f=lambda Tb: tec(I,Tb+273.15-dc,Tamb+273.15+dhs)[0]-(Tamb-Tb)/Rins(t_mm)
    return brentq(f,-30,Tamb+1)
Ta=np.linspace(22,40,37)
fig,ax=plt.subplots(1,3,figsize=(7.2,2.5))
for t,c in zip([20,30,40],C):
    ax[0].plot(Ta,[Teq(x,2.5,t) for x in Ta],color=c,label=f'{t} mm foam')
ax[0].axhspan(4,8,color=C[2],alpha=.18); ax[0].set_xlabel('Ambient (°C)'); ax[0].set_ylabel('Steady bay temp. (°C)'); ax[0].set_title('(a) Equilibrium, $I$=2.5 A [A]'); ax[0].legend(fontsize=6.3,frameon=False)
for Tamb,c in zip([25,30,35,40],C):
    Is=np.linspace(.2,4.0,60); cop=[]
    for I in Is:
        Q,P=tec(I,279.15,Tamb+273.15+8); cop.append(Q/P if Q>0 else np.nan)
    ax[1].plot(Is,cop,color=c,label=f'{Tamb} °C')
ax[1].set_ylim(0,2.5); ax[1].set_xlabel('TEC current (A)'); ax[1].set_ylabel('COP = $Q_c/P_{el}$'); ax[1].set_title('(b) TEC COP at $T_c$=6 °C [A]'); ax[1].legend(fontsize=6.3,frameon=False,title='ambient',title_fontsize=6.3)
def rhs(t,y,Tamb,I,t_mm,open_):
    Tb=y[0]; Q,P=tec(I,Tb+273.15-2,Tamb+273.15+8)
    Qo=30. if open_(t) else 0.
    return [((Tamb-Tb)/Rins(t_mm)+Qo-max(Q,0))/Cb]
for Tamb,c in zip([25,30],C):
    opens=lambda t: any(a<=t<a+20 for a in range(1800,7200,900))
    s=solve_ivp(rhs,[0,7200],[Tamb],args=(Tamb,2.5,20,opens),max_step=5)
    ax[2].plot(s.t/60,s.y[0],color=c,label=f'{Tamb} °C ambient')
ax[2].axhspan(4,8,color=C[2],alpha=.18); ax[2].set_xlabel('Time (min)'); ax[2].set_ylabel('Bay temp. (°C)'); ax[2].set_title('(c) Pull-down, door openings [A]'); ax[2].legend(fontsize=6.3,frameon=False)
plt.tight_layout(); plt.savefig('../figures/thermal.png',dpi=220); plt.close()
th=dict(Sm=Sm,Rm=Rm,K=K,Rins20=Rins(20),Rins30=Rins(30),Rins40=Rins(40),
  leak25=(25-6)/Rins(20),leak40=(40-6)/Rins(20))
for Tamb in (25,30,35,40):
    Q,P=tec(2.5,279.15,Tamb+273.15+8); th[f'Q{Tamb}']=Q; th[f'P{Tamb}']=P; th[f'COP{Tamb}']=Q/P
    th[f'Teq20_{Tamb}']=Teq(Tamb,2.5,20); th[f'Teq30_{Tamb}']=Teq(Tamb,2.5,30); th[f'Teq40_{Tamb}']=Teq(Tamb,2.5,40)
# pull-down time to 8C from ambient 25
s=solve_ivp(rhs,[0,20000],[25.],args=(25,2.5,20,lambda t:False),max_step=5,events=lambda t,y,*a:y[0]-8)
th['pull25']=float(s.t_events[0][0]/60) if len(s.t_events[0]) else None
out['th']=th
# ---------- power / docking
Eu=460.8; etac=.92; Pmot=40.
cases={'No TEC':(103.5-Pmot,Pmot),'TEC':(118.5-Pmot,Pmot),'Orin15 no TEC':(88.5-Pmot,Pmot),'Orin15 + TEC':(103.5-Pmot,Pmot)}
pw={}
for dm in (1.0,.6,.3):
    for nm,(Pn,Pm) in cases.items():
        P=(Pn+dm*Pm)/etac; t=Eu/P; pw[f'{nm}|{dm}']=dict(P=P,t=t)
Pchg=250.; 
for dm in (1.0,.6,.3):
    for nm in cases:
        P=pw[f'{nm}|{dm}']['P']; need=max(0,P*8-Eu); pw[f'{nm}|{dm}']['dock_h']=need/Pchg  # dock hours (charging power net into pack, assumed)
out['pw']=pw
# ---------- trigger separability
dth=np.deg2rad(np.linspace(30,90,121)); T=np.linspace(.2,3,141)
peak=1.875*dth[:,None]/T[None,:]
fig,ax=plt.subplots(1,2,figsize=(7.2,2.6))
cs=ax[0].contourf(np.rad2deg(dth),T,peak.T,levels=[0,1.2,2,3,5,10,40],cmap='YlOrRd'); ax[0].contour(np.rad2deg(dth),T,peak.T,levels=[1.2],colors='k',linewidths=1)
ax[0].set_xlabel('Torso inclination change (deg)'); ax[0].set_ylabel('Movement duration (s)'); ax[0].set_title('(a) Peak $\\dot\\theta$ of a smooth lean [S]')
plt.colorbar(cs,ax=ax[0],label='rad/s',pad=.02)
for nm,(d,Tt,mk) in {'tie shoes':(60,2.0,'o'),'chair-to-stand lean':(50,1.0,'s'),'reach/pick up':(55,0.8,'^'),'sit-down':(45,1.2,'D'),'fast collapse':(75,0.5,'X')}.items():
    ax[0].plot(d,Tt,mk,color='k',ms=5); ax[0].text(d-1.5 if d>70 else d+1.5,Tt+(.12 if d>70 else 0),nm,fontsize=5.8,ha='right' if d>70 else 'left')
ax[0].set_ylim(.2,3)
# persistence: fraction of time thdot>=1.2 for smoothstep
def sat(d,Tt):
    t=np.linspace(0,Tt,2000); x=t/Tt; th_dot=d*(30*x**2-60*x**3+30*x**4)/Tt
    ok=th_dot>=1.2; 
    # longest continuous run
    best=0;cur=0
    for o in ok:
        cur=cur+1 if o else 0; best=max(best,cur)
    return best*(Tt/2000)
Ts=np.linspace(.2,2.5,60)
for d,c in zip([45,60,75],C): ax[1].plot(Ts,[sat(np.deg2rad(d),x)*1000 for x in Ts],color=c,label=f'$\\Delta\\theta$={d}°')
ax[1].axhline(400,color='k',ls='--',lw=.8); ax[1].text(1.4,420,'$\\tau_p$ = 400 ms',fontsize=7)
ax[1].set_xlabel('Movement duration (s)'); ax[1].set_ylabel('Longest run with $\\dot\\theta\\geq$1.2 (ms)'); ax[1].set_title('(b) Persistence criterion [S]'); ax[1].legend(fontsize=6.5,frameon=False)
plt.tight_layout(); plt.savefig('../figures/trig.png',dpi=220); plt.close()
tr={}
for nm,(d,Tt) in {'tie':(60,2.0),'lean':(50,1.0),'reach':(55,.8),'sit':(45,1.2),'collapse':(75,.5)}.items():
    tr[nm]=dict(peak=1.875*np.deg2rad(d)/Tt,run=sat(np.deg2rad(d),Tt)*1000)
out['tr']=tr
json.dump(out,open('../results/des/models.json','w'),indent=1,default=float)
print(json.dumps(out,indent=1,default=lambda x: round(float(x),3))[:4000])
