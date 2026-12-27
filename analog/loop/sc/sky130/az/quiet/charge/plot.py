from results import *
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.ticker import FormatStrFormatter
ink='#132f48';gray='#65788a';teal='#047d7b';gold='#ba7829';red='#ba5037'
plt.rcParams.update({'font.size':10,'axes.spines.top':False,'axes.spines.right':False,'text.color':ink,'axes.labelcolor':ink,'axes.edgecolor':gray})
fig,axes=plt.subplots(2,2,figsize=(12.2,8.2))
fig.subplots_adjust(left=.10,right=.97,bottom=.105,top=.84,wspace=.33,hspace=.49)
fig.text(.06,.938,'Reducing charge noise in the pitch integrator',weight='bold',fontsize=20)
fig.text(.06,.892,'400 kHz   /   SKY130A TT, 27 °C   /   differential output at 0.90 T   /   low band 1.96–19.6 Hz',color=gray)
keys=['ref','shortR','mixR','bank6R']
names=['Previous','Compact','Balanced','Large bank']
colors=[red,gold,teal,gray]
D={r['name']:r for r in rows('designs.csv')}
ax=axes[0,0]
ax.axvspan(1.96,19.6,color='#e5edf0')
for k,name,c,ls in zip(keys,names,colors,['-','-','-','--']):
    a=[r for r in rows('spectra.csv') if r['name']==k]
    ax.loglog([float(r['Hz']) for r in a],[float(r['V2_Hz'])**.5*1e6 for r in a],ls,lw=2,color=c,label=name)
ax.set(xlabel='Offset (Hz)',ylabel='µV / √Hz',xlim=(1.96,196000))
ax.legend(frameon=False,ncol=2,fontsize=8)
ax.set_title('A    The benefit is concentrated at low offsets',loc='left',weight='bold',fontsize=11)
ax=axes[0,1]
for j,k in enumerate(keys):
    a={r['group']:float(r['LF_uV']) for r in rows('sources.csv') if r['name']==k}
    ax.bar(np.arange(3)+(j-1.5)*.19,[a[q] for q in ('TRACK','CLAMP','Packet switches')],color=colors[j],width=.17)
ax.set_xticks(range(3),['Track','Clamp','Packet switches'])
ax.set_ylabel('Low-band contribution (µV RMS)')
ax.set_title('B    Noise transferred at switch opening',loc='left',weight='bold',fontsize=11)
ax=axes[1,0]
for k,r in D.items():
    x,y=float(r['area_mm2']),float(r['LF_uV'])
    if k in keys:
        c=colors[keys.index(k)]
        ax.plot(x,y,'o',color=c,ms=10)
        ax.annotate(names[keys.index(k)],(x,y),xytext=(7,4),textcoords='offset points')
    else:ax.plot(x,y,'o',color='#b3c3cf',ms=7)
ax.set(xlim=(.15,.386),ylim=(35,96),xlabel='Two-stage plate area estimate (mm²)',ylabel='Low-band noise (µV RMS)')
ax.xaxis.set_major_formatter(FormatStrFormatter('%.2f'))
ax.set_title('C    Little gain beyond the balanced bank',loc='left',weight='bold',fontsize=11)
ax=axes[1,1]
for j,k in enumerate(keys):
    r=[r for r in rows('settling.csv') if r['name']==k and r['fine']=='2000']
    recover=float(next(m['restore_ns'] for m in r if m['kind']=='pre'))
    end=175 if not j else 375
    if j:ax.barh(j,recover,color=colors[j],height=.34)
    else:ax.barh(j,175,color=colors[j],height=.34,hatch='//',edgecolor='white')
    ax.plot([end,end],[j-.28,j+.28],color=ink,lw=2)
    ax.text(182 if j==0 else 10,j,'Missed 175 ns aperture' if not j else f'{recover:.0f} ns',color=ink if not j else 'white',va='center',fontsize=9)
ax.set_yticks(range(4),names)
ax.set(xlim=(0,400),xlabel='Time from reconnection (ns)   /   line marks sample edge')
ax.invert_yaxis()
ax.set_title('D    Full-scale recovery to 100 ppm',loc='left',weight='bold',fontsize=11)
for ax in axes.flat:
    ax.set_axisbelow(True)
    ax.grid(axis='y',alpha=.16)
fig.savefig(HERE/'tradeoffs.png',dpi=160)
