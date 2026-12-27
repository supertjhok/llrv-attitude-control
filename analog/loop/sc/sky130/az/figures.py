"""Waveforms, drift and sampled differential spectra from local runs."""
from tune import selected
from pitch import *
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

blue='#116973'
orange='#bc552f'
grey='#5b6780'
ink='#172b43'
plt.rcParams.update({'font.size':10,'axes.spines.top':False,'axes.spines.right':False,
                     'text.color':ink,'axes.labelcolor':ink,'axes.edgecolor':grey})
fig,axes=plt.subplots(2,2,figsize=(12,8))
fig.subplots_adjust(top=.86,hspace=.52,wspace=.30,bottom=.11)
fig.text(.07,.94,'Keeping the state through autozero',fontsize=20,weight='bold')
fig.text(.07,.90,'SKY130A   /   TT, 27 °C   /   2,000 updates per model second   /   differential samples at 0.90 T',color=grey)
ax=axes[0,0]
t,x,z=capture(**selected(200),level=1,cycles=32)
keep=(t>=30)&(t<=31)
q=(z['v(xp)']-z['v(xm)'])/.36
ax.axvspan(.078,.37,color='#ffeccc')
ax.plot(t[keep]-30,x[keep],color=orange,label='OTA output')
ax.plot(t[keep]-30,(x-q)[keep],color=blue,label='Output − summing node')
ax.set(xlabel='Fraction of clock period',ylabel='Normalized rate',xlim=(0,1))
ax.set_title('A    Stored differential voltage, cycle 31',loc='left',weight='bold')
ax.legend(frameon=False,fontsize=9,loc='lower right')
ax.text(.13,.006,'Null',color=orange)
ax.axvline(.90,color=grey,ls=':')
save('cycle.csv',[dict(phase=a-30,output=b,stored=c) for a,b,c in zip(t[keep],x[keep],(x-q)[keep])])
ax=axes[0,1]
for s,col in [(200,blue),(500,orange)]:
    for fine in (0,1):
        a=[r for r in rows('tuned.csv',s) if float(r['pre']) and int(r['fine'])==fine]
        ax.plot([float(r['pre']) for r in a],[float(r['late_ppm']) for r in a],'o--' if fine else 'o-',color=col,
                label=f'{s*2} kHz'+(' refined' if fine else ''))
ax.axhline(0,color=grey,lw=.7)
ax.set_title('B    Residual drift after charge return',loc='left',weight='bold')
ax.set(xlabel='Initial state',ylabel='ppm per update',ylim=(-.30,.12))
ax.legend(frameon=False,fontsize=8,loc='lower left')
ax=axes[1,0]
for s,col in [(200,blue),(500,orange)]:
    for mode in ('old','tuned'):
        f,p=spectrum(s,mode,26)
        v=np.sqrt(p)*.36e6/(1.01129 if mode=='old' else 1)
        ax.loglog(f,v,'--' if mode=='old' else '-',color=col,label=f'{s*2} kHz  '+('CDS' if mode=='old' else 'input AZ'))
ax.set_title('C    Sampled noise, 53 sidebands',loc='left',weight='bold')
ax.set(xlabel='Offset frequency (Hz)',ylabel='µV / √Hz, differential')
ax.legend(frameon=False,fontsize=8)
ax=axes[1,1]
ix=np.arange(4)
for j,m in enumerate([16,26]):
    a=[float(r['open_us'])/1000 for s in (200,500) for r in rows('summary.csv',s) if r['mode'] in ('old','tuned') and int(r['M'])==m]
    bars=ax.bar(ix+(j-.5)*.37,a,width=.35,color=(grey,blue)[j],label=f'{2*m+1} sidebands')
    ax.bar_label(bars,fmt='%.2f',fontsize=8,padding=3)
ax.set_xticks(ix,['CDS\n400 kHz','Input AZ\n400 kHz','CDS\n1 MHz','Input AZ\n1 MHz'])
ax.set(ylabel='RMS error (model ms)',ylim=(0,5.4))
ax.set_title('D    Projected thruster opening error',loc='left',weight='bold')
ax.legend(frameon=False,ncol=2,fontsize=8)
for ax in axes.flat:
    ax.grid(axis='y',alpha=.16)
    ax.set_axisbelow(True)
fig.savefig(HERE/'results.png',dpi=165)
