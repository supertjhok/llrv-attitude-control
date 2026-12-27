"""Plot the evidence. Needs bench.py outputs for the switch waveforms."""
from circuit import HERE,RUN,np,raw,csv,save
import matplotlib.pyplot as plt
from matplotlib.ticker import ScalarFormatter,NullLocator
ink,blue,red,gray,paper,gold='#142e40','#007e78','#b64624','#506574','#faf9f4','#945b07'
plt.rcParams.update({'font.size':10,'text.color':ink,'axes.labelcolor':ink,
                     'xtick.color':gray,'ytick.color':gray,'axes.titleweight':'bold'})
def table(name):
    with (HERE/(name+'.csv')).open() as f:return list(csv.DictReader(f))

fig,axs=plt.subplots(2,2,figsize=(13,8.9),facecolor=paper)
fig.subplots_adjust(.08,.095,.97,.865,hspace=.47,wspace=.24)
fig.text(.08,.95,'The clock sets the pace. The readout sets the error.',fontsize=21,weight='bold')
fig.text(.08,.91,'LLRV pitch command    /    200× speed    /    100 model seconds    /    230 reference openings',fontsize=12,color=gray)
for a in axs.flat:
    a.set_facecolor(paper)
    a.spines[:].set_visible(False)
    a.grid(axis='y',c='#d4dcdb',lw=.8)
    a.set_axisbelow(True)
    a.tick_params(length=0,pad=6)
def title(a,s):
    a.set_title(s,loc='left',pad=11,fontsize=12)
def finish(a):
    a.legend(frameon=False,fontsize=9,loc='best')
a,b,c,d=axs.flat
title(a,'01    A single charge packet in LTspice')
for k,color in [('189',red),('828',blue)]:
    z=raw(RUN/(k+'_200000.raw'))
    t=z['time']*2e5-14
    sel=(t>.47)&(t<.99)
    q0=np.interp(.47,t,z['q'])
    for key in ['q','rate'] if k=='828' else ['q']:
        a.plot(t[sel]*5,(z[key][sel]-q0)*1e3,lw=1.6,c=color if key=='q' else ink,
               label='OPA'+k+' raw' if key=='q' else 'OPA828 held + lead')
a.axvspan(4,4.5,color=blue,alpha=.1)
a.text(4.25,-34,'read',ha='center',color=blue)
a.set(xlabel='Time in the 5 µs clock period (µs)',ylabel='Rate change (1 ideal step = 1)')
finish(a)
title(b,'02    Timing across the full maneuver')
for tag,name,col in [('0','Hold',gray),('0.3','Hold + lead',red),('ramp','Ramp',blue)]:
    v=[r for r in table('timing') if r['lead']==tag and r['shift']=='0' and 200<=int(r['N'])<=5000]
    b.loglog([int(r['N']) for r in v],[1000*float(r['open_ms']) for r in v],'-o',color=col,ms=4,label=name)
b.axhline(22.19,ls=':',color=ink,lw=1.2,label='Tuned continuous (TI)')
b.set(xlabel='Updates per model second',ylabel='Opening RMS (model µs)',xticks=[200,500,1000,2000,5000])
b.xaxis.set_major_formatter(ScalarFormatter())
b.xaxis.set_minor_locator(NullLocator())
b.legend(frameon=True,facecolor=paper,edgecolor='none',framealpha=1.,fontsize=9,loc='lower left')
title(c,'03    Late openings lock to the sampling clock')
from study import solve,reference
ref=reference()[0]
for n,col in [(1000,red),(2000,gold),(2500,gray),(1000,blue)]:
    ramp=col==blue
    e=solve(n,ramp=ramp)[0][::2][:230,0]
    c.plot(np.arange(1,231),(e-ref[:,0])*1000,color=col,lw=1.8,label=('Ramp' if ramp else 'Lead')+f'  ·  {n:,}')
c.set(xlabel='Opening number',ylabel='Signed shift (model ms)',xlim=(1,230))
finish(c)
title(d,'04    Ramp readout with modeled imperfections')
sp=table('spread')
for key,name,col in [('nominal','Ideal packets',ink),('thermal','Thermal',blue),('ratios','Ratios',gold),('both','Both',red)]:
    v=[r for r in sp if r['read']=='ramp' and r['mode']==('both' if key=='nominal' else key)]
    d.loglog([int(r['N']) for r in v],[float(r['nominal_ms' if key=='nominal' else 'opening_rms_ms'])*1000 for r in v],'-o',ms=5,lw=1.7,label=name,c=col)
d.set(xlabel='Updates per model second',ylabel='Opening RMS (model µs)',xticks=[500,1000,2000,4000])
d.xaxis.set_major_formatter(ScalarFormatter())
d.xaxis.set_minor_locator(NullLocator())
finish(d)
fig.text(.08,.018,'Panels 2–4 use a reduced sampled model for the SC circuit. Panel 4 uses 32 draws per point, ±25 ppm ratios and a conditional thermal noise budget.',color=gray,fontsize=9)
fig.savefig(HERE/'performance.png',dpi=160)
