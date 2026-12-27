import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from statistics400 import *
blue,red,green,ink='#245895','#bc4223','#008572','#152644'
plt.rcParams.update({'text.color':ink,'axes.labelcolor':ink,'font.size':10,'axes.spines.top':False,
                     'axes.spines.right':False,'axes.titleweight':'bold','axes.titlelocation':'left'})
fig,axes=plt.subplots(2,2,figsize=(12.3,8))
fig.subplots_adjust(hspace=.5,wspace=.27,top=.855,left=.08,bottom=.09,right=.97)
fig.text(.08,.94,'Balanced SKY130 integrator    /    400 kHz',weight='bold',size=19)
fig.text(.08,.897,'32-cycle transient screens   •   64 mismatch draws   •   Coupled two-stage periodic noise at zero drive',size=11)
a,b,c,d=axes.flat
for ax in axes.flat:
    ax.grid(True,color='#e2e8ef')
    ax.set_axisbelow(True)
p=read('pvt')[:45]
for i,t in enumerate((-40,27,125)):
    r=p[p['C']==t]
    a.scatter(np.arange(15)+.15*(i-1),r['pre_ppm'],s=34,c=[blue,green,red][i],label=f'{t} °C')
a.axhline(100,c=ink,ls='--',lw=1)
a.set_xticks([1,4,7,10,13],['TT','SS','FF','SF','FS'])
a.set_yscale('log')
a.set_ylim(1.5,900)
a.set_ylabel('Error at 0.499 T (ppm FS)')
a.set_xlabel('Within each group, 1.62 / 1.80 / 1.98 V')
a.set_title('16 of 45 corners miss the 100 ppm target',pad=11)
a.legend(ncol=3,fontsize=9,loc='lower center',framealpha=.95,borderpad=.2)
m=read('mismatch')
x=((m['csp_fF']+m['csm_fF'])/106.5645-1)*100
b.scatter(x,m['gain_ppm']/1e4,s=24,c=green)
b.plot([-1,1],[-1,1],lw=1,c=ink,ls='--')
b.set_title('Sampler mismatch predicts gain error',pad=11)
b.set_xlabel('Mean sampling capacitance error (%)')
b.set_ylabel('Measured gain error (%)')
s=read('joint5120')
for key,col,lab in [('sum_y',ink,'Angle, total'),('q_y',red,'Via rate stage'),('y_y',green,'Local to angle stage')]:
    c.loglog(s['Hz'],np.sqrt(s[key])*1e6,c=col,label=lab,lw=2,ls='--' if key=='q_y' else '-')
c.set_title('Rate noise dominates angle at low offsets',pad=11)
c.set_xlabel('Offset (Hz)')
c.set_ylabel('Angle output (µV/√Hz)')
c.legend(frameon=False)
for key,col,lab in [('ra',blue,'Rate read vs. sampling edge'),('ry',red,'Rate read vs. angle read')]:
    d.semilogx(s['Hz'],coherence(s,key),c=col,lw=2.3,label=lab)
d.set_title('Coherence depends on the two read times',pad=11)
d.set_xlabel('Offset (Hz)')
d.set_ylabel('Magnitude-squared coherence')
d.legend(loc='upper right',frameon=False,fontsize=9)
d.set_ylim(-.04,1.05)
fig.savefig(D/'qualification.png',dpi=155)
