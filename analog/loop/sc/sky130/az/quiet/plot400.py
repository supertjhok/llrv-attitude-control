from budget import *
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
ink='#142f47'; before='#c25634'; after='#057579'; grey='#596f88'
plt.rcParams.update({'axes.spines.top':False,'axes.spines.right':False,'axes.edgecolor':grey,
                     'font.size':10,'text.color':ink,'axes.labelcolor':ink})
fig,axs=plt.subplots(2,2,figsize=(12.5,8.3))
fig.subplots_adjust(left=.125,right=.97,bottom=.1,top=.85,hspace=.46,wspace=.39)
fig.text(.05,.94,'Noise in a 400 kHz switched integrator',fontsize=21,weight='bold')
fig.text(.05,.893,'SKY130A    /    TT, 27 °C    /    differential read at 0.90 T    /    one cell    /    200× model speed',color=grey)
def table(n):
    with (ROOT/n).open() as f:return list(csv.DictReader(f))
groups=table('budget.csv')
rms={(r['case'],r['method']):float(r['rms_uV']) for r in table('convergence.csv')}
ax=axs[0,0]
grp=['TRACK','CLAMP','NULL','Input other','Input flicker','PMOS source','Packet switches']
y=np.arange(len(grp))
for j,(tag,color,name) in enumerate([('base5120',before,'Original'),('opt5120',after,'Revised')]):
    a={r['group']:float(r['rms_uV']) for r in groups if r['case']==tag and r['method']=='bdf2_16'}
    ax.barh(y+.18*(2*j-1),[a[k] for k in grp],height=.33,color=color,label=name)
ax.set_yticks(y,['Track','Clamp','Null','Pair, other','Pair, flicker','PMOS load','Packet'])
ax.invert_yaxis()
ax.set_xlabel('Contribution (µV RMS, 19.6 Hz to 196 kHz)')
ax.legend(frameon=False,loc='lower right')
ax.set_title('A    Where the noise enters',loc='left',weight='bold')
ax=axs[0,1]
for tag,color,label in [('base5120',before,'Original'),('opt5120',after,'Revised')]:
    d=load(tag,'full')
    ax.loglog(d['hz'],np.sqrt(d['psd'].sum(0))*1e6,color=color,label=label,lw=2.3)
ax.axvspan(1.96,19.6,color='#dce5ed',alpha=.6)
ax.set(xlabel='Offset frequency (Hz)',ylabel='Differential µV / √Hz',xlim=(1.96,196000))
ax.legend(frameon=False)
ax.set_title('B    Slow fluctuations remain',loc='left',weight='bold')
ax=axs[1,0]
for prefix,k,color,label in [('base','dump',before,'Original'),('opt','cap10',after,'Revised')]:
    vals=[rms[(t,'bdf2_4')] for t in [k]+[prefix+str(p) for p in [2560,5120,10240]]]
    ax.plot(range(4),vals,'o-',lw=2,color=color,label=label)
    ax.annotate(f'{vals[-1]:.1f} µV',(3,vals[-1]),xytext=(-50,9),textcoords='offset points')
    native=rms['native' if prefix=='base' else 'optM26','native']
    ax.axhline(native,color=color,ls='--',lw=1)
ax.set_xticks(range(4),['1,280','2,560','5,120','10,240'])
ax.set(xlabel='Phase points per period',ylabel='Integrated noise (µV RMS)',ylim=(55,204))
ax.text(.02,.31,'Dashed lines show 53-sideband PNoise',transform=ax.transAxes,color=grey,fontsize=9)
ax.set_title('C    Periodic time-grid convergence',loc='left',weight='bold')
ax=axs[1,1]
data=[r for r in table('loads.csv') if r['kind']=='pre' and float(r['value'])==1]
for i,r in enumerate(data):
    x=abs(float(r['result']));v=rms[r['case'],'bdf2_4']
    ax.plot(x,v,'o',ms=10,color=after if i==0 else grey)
    ax.annotate(r['case'][3:]+' pF',(x,v),xytext=(8,3),textcoords='offset points')
ax.set(xlabel='Full-scale hold loss (ppm per update)',ylabel='Noise at 1,280 phases (µV RMS)',xlim=(0,1.75),ylim=(60,80))
ax.set_title('D    Extra load costs settling time',loc='left',weight='bold')
for ax in axs.flat:
    ax.grid(axis='y',alpha=.18)
    ax.set_axisbelow(True)
fig.savefig(ROOT/'noise.png',dpi=160)
