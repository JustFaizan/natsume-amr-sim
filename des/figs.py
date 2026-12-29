import numpy as np, json
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
from scipy.integrate import solve_ivp
from scipy.optimize import brentq
plt.rcParams.update({'font.family':'DejaVu Sans','font.size':10,'axes.labelsize':10.5,'axes.titlesize':10,'xtick.labelsize':9.5,'ytick.labelsize':9.5,
 'legend.fontsize':9,'axes.spines.top':False,'axes.spines.right':False,'axes.grid':True,'grid.alpha':.3,'lines.linewidth':2,
 'pdf.fonttype':42,'svg.fonttype':'none'})
C=['#1f5f8b','#d1495b','#2a9d8f','#e9a03b','#6a4c93','#555555']
W,H=3.45,2.7
def new(): return plt.subplots(figsize=(W,H))
def save(fig,n):
    fig.tight_layout(pad=.4); fig.savefig(f'../figures/{n}.pdf'); fig.savefig(f'../figures/{n}.svg'); plt.close(fig)
des=json.load(open('../results/des/des.json')); tl=np.load('../results/des/des_tl.npz'); sens=json.load(open('../results/des/sens.json'))
pol=list(des); keys=[p.replace(' ','_').replace('=','').replace('.','') for p in pol]
short=['Manual N=10','Manual N=20','PTS','Robot Td=10','Robot Td=15','Robot Td=20']
f,a=new()
for k,p,c in zip(keys,short,C):
    x=np.sort(tl[k][::7]); a.plot(x,np.arange(1,len(x)+1)/len(x),color=c,label=p)
a.axvline(12,color='k',ls='--',lw=1.2); a.text(14,.05,'12 min target',fontsize=9)
a.set_xlim(0,150); a.set_xlabel('Ward-to-lab delay per tube (min)'); a.set_ylabel('Empirical CDF'); a.legend(frameon=False,loc='lower right'); save(f,'des_cdf')
f,a=new(); xx=np.arange(6)
a.bar(xx-.2,[des[p]['mean'] for p in pol],.4,color=C[0],label='Mean'); a.bar(xx+.2,[des[p]['p95'] for p in pol],.4,color=C[3],label='95th pct.')
a.set_xticks(xx); a.set_xticklabels(['Man.\nN=10','Man.\nN=20','PTS','Robot\n10','Robot\n15','Robot\n20'],fontsize=8.5); a.set_ylabel('Delay (min)'); a.legend(frameon=False); save(f,'des_bar')
f,a=new()
for Td,c in zip([10,15,20],C):
    a.plot([4,8,12],[sens[f"{l}|0.02|{Td}"][0] for l in (4,8,12)],'o-',color=c,label=f'$T_d$={Td} min')
    a.plot([4,8,12],[sens[f"{l}|0.1|{Td}"][0] for l in (4,8,12)],'s--',color=c,alpha=.6)
a.axhline(12,color='k',ls=':',lw=1.2); a.set_yscale('log'); a.set_yticks([10,20,50,100]); a.set_yticklabels(['10','20','50','100'])
a.set_xticks([4,8,12]); a.set_xlabel('Tubes per hour per ward'); a.set_ylabel('Mean delay (min)'); a.legend(frameon=False,title='solid: 2% skip, dashed: 10%',title_fontsize=8.5); save(f,'sens')
g=9.81;b=.20
def atip(b,h,p=0): return g*(b*np.cos(p)-h*np.sin(p))/(h*np.cos(p)+b*np.sin(p))
f,a=new(); ph=np.deg2rad(np.linspace(0,6,50))
for hh,c in zip([.45,.55,.65],C): a.plot(np.rad2deg(ph),[atip(b,hh,p) for p in ph],color=c,label=f'$h_{{CG}}$={hh} m')
a.axhline(.6,color='k',ls='--'); a.text(.2,.8,'$a_{safe}$=0.6',fontsize=9); a.set_xlabel('Cross-slope (deg)'); a.set_ylabel('$a_{tip}$ (m/s²)'); a.legend(frameon=False); save(f,'stab_tip')
f,a=new(); v=np.linspace(0,1,100); R=v**2/.6
a.plot(v,R,color=C[0]); a.fill_between(v,R,2,color=C[0],alpha=.12); a.set_ylim(0,2); a.text(.25,1.2,'admissible region'); a.set_xlabel('Speed $v$ (m/s)'); a.set_ylabel('Min. turn radius (m)'); save(f,'stab_turn')
f,a=new(); v=np.linspace(.2,1.2,50)
for mu,c in zip([.3,.5,.7],C): a.plot(v,v*.3+v**2/(2*min(4.,mu*g)),color=c,label=f'e-stop, $\\mu$={mu}')
a.plot(v,v*.3+v**2/1.2,'k--',label='controlled, 0.6 m/s²'); a.set_xlabel('Speed $v$ (m/s)'); a.set_ylabel('$d_{stop}$ (m)'); a.legend(frameon=False); save(f,'stab_stop')
Sm=15.4/300; Rm=232/300*15.4/6; K=232/(2*300*68)*15.4*6; Cb=2200.
def tec(I,Tc,Th): return Sm*I*Tc-.5*I**2*Rm-K*(Th-Tc), Sm*I*(Th-Tc)+I**2*Rm
Ri=lambda t:(t/1000)/(.03*.25)
def Teq(Ta,I,t): return brentq(lambda Tb: tec(I,Tb+273.15-2,Ta+273.15+8)[0]-(Ta-Tb)/Ri(t),-30,Ta+1)
f,a=new(); Ta=np.linspace(22,40,37)
for t,c in zip([20,30,40],C): a.plot(Ta,[Teq(x,2.5,t) for x in Ta],color=c,label=f'{t} mm foam')
a.axhspan(4,8,color=C[2],alpha=.2); a.text(22.5,5.2,'4–8 °C band',fontsize=9); a.set_xlabel('Ambient (°C)'); a.set_ylabel('Steady bay temp. (°C)'); a.legend(frameon=False,loc='upper left'); save(f,'th_eq')
f,a=new()
for T,c in zip([25,30,35,40],C):
    Is=np.linspace(.2,4,60); cop=[ (lambda q:q[0]/q[1] if q[0]>0 else np.nan)(tec(I,279.15,T+281.15)) for I in Is]
    a.plot(Is,cop,color=c,label=f'{T} °C')
a.set_ylim(0,1.3); a.set_xlabel('TEC current (A)'); a.set_ylabel('COP'); a.legend(frameon=False,title='ambient',title_fontsize=9); save(f,'th_cop')
f,a=new()
def rhs(t,y,T,I,tm):
    Q,_=tec(I,y[0]+273.15-2,T+281.15); o=30. if any(s<=t<s+20 for s in range(1800,7200,900)) else 0.
    return [((T-y[0])/Ri(tm)+o-max(Q,0))/Cb]
for T,c in zip([25,30],C):
    s=solve_ivp(rhs,[0,7200],[T],args=(T,2.5,20),max_step=5); a.plot(s.t/60,s.y[0],color=c,label=f'{T} °C ambient')
a.axhspan(4,8,color=C[2],alpha=.2); a.set_xlabel('Time (min)'); a.set_ylabel('Bay temp. (°C)'); a.legend(frameon=False); save(f,'th_pull')
f,a=new(); dth=np.deg2rad(np.linspace(30,90,121)); T=np.linspace(.2,3,141); pk=1.875*dth[:,None]/T[None,:]
cs=a.contourf(np.rad2deg(dth),T,pk.T,levels=[0,1.2,2,3,5,10,40],cmap='YlOrRd'); a.contour(np.rad2deg(dth),T,pk.T,levels=[1.2],colors='k',linewidths=1.8)
for nm,(d,Tt,mk,ha,dx) in {'tie shoes':(60,2.0,'o','left',2),'sit-down':(45,1.2,'D','left',2),'lean':(50,1.0,'s','left',2),'reach':(55,.8,'^','left',2),'collapse':(75,.5,'X','right',-2)}.items():
    a.plot(d,Tt,mk,color='k',ms=6); a.text(d+dx,Tt+.08,nm,fontsize=8.5,ha=ha)
a.set_xlabel('Torso inclination change (deg)'); a.set_ylabel('Movement duration (s)'); a.set_ylim(.2,3); cb=f.colorbar(cs,ax=a,pad=.02); cb.set_label('Peak rate (rad/s)',fontsize=9); save(f,'trig_rate')
def sat(d,Tt):
    t=np.linspace(0,Tt,2000); x=t/Tt; r=d*(30*x**2-60*x**3+30*x**4)/Tt>=1.2; best=cur=0
    for o in r: cur=cur+1 if o else 0; best=max(best,cur)
    return best*Tt/2000*1000
f,a=new(); Ts=np.linspace(.2,2.5,60)
for d,c in zip([45,60,75],C): a.plot(Ts,[sat(np.deg2rad(d),x) for x in Ts],color=c,label=f'$\\Delta\\theta$={d}°')
a.axhline(400,color='k',ls='--'); a.text(1.45,420,'$\\tau_p$=400 ms',fontsize=9); a.set_xlabel('Movement duration (s)'); a.set_ylabel('Longest run above 1.2 rad/s (ms)'); a.legend(frameon=False); save(f,'trig_run')
