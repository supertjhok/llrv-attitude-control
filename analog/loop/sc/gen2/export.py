"""Rebuild the selected decks and comparison graphic."""
import csv
import matplotlib.pyplot as plt
from bridge import HERE,RUN,raw,deck,np
from chain import cases,SELECTED
from system_study import table

def export():
    for speed,prefix in SELECTED.items():
        key=prefix+'_band'+str(speed)
        params=dict(cases())[key]
        (HERE/f'bench_{speed}.cir').write_text(deck(local=True,**params),encoding='ascii')
        params.pop('initial')
        params.pop('value')
        # Shortened idle interval as in generation one. A large, slow run.
        params.update(mode='loop',cycles=2040)
        (HERE/f'pilot_{speed}.cir').write_text(deck(local=True,**params),encoding='ascii')

def plot():
    ink,blue,red,gray,paper='#142e40','#007e78','#b64624','#506574','#faf9f4'
    fig,axs=plt.subplots(2,2,figsize=(13,8.7),facecolor=paper)
    fig.subplots_adjust(.09,.105,.97,.86,hspace=.51,wspace=.26)
    fig.text(.09,.945,'Switch order, charge injection and firing accuracy',fontsize=21,color=ink,weight='bold')
    fig.text(.09,.897,'Differential SC pitch computer    /    2,000 updates per model second    /    OPA828',fontsize=12,color=gray)
    a,b,c,d=axs.flat
    for axis in axs.flat:
        axis.set_facecolor(paper)
        axis.spines[:].set_visible(False)
        axis.grid(axis='y',c='#d4dcdb',lw=.8)
        axis.set_axisbelow(True)
        axis.tick_params(length=0,pad=6,labelcolor=gray)
    for ax,title in zip(axs.flat,['01    Release the reference first','02    Dummy gate at the hold capacitor',
                                  '03    Filtering at the pilot dead band','04    Full maneuver, eight clock phases']):
        ax.set_title(title,loc='left',color=ink,weight='bold',pad=10)
    br=table('bridge')
    for y,color,label,w in [('q_ppm',blue,'Rate',-.16),('y_ppm',red,'Angle',.16)]:
        a.bar(np.arange(3)+w,[br[k][y] for k in ['fine_signal_first','together','fine']],.3,color=color,label=label)
    a.set(yscale='log',xticks=range(3),xticklabels=['Signal first','Together','Reference first'],ylabel='Gain error (ppm)',ylim=(1,60000))
    a.legend(frameon=False)
    with (HERE/'hold.csv').open() as f:hold=list(csv.DictReader(f))
    for key,label,color in [('off','None',red),('quarter','Quarter width',gray),('bare','Half width',blue)]:
        vals=sorted((float(r['state']),float(r['pedestal_uV'])) for r in hold if r['case']==key and float(r['derivative'])==0)
        x,v=np.array(vals).T
        b.plot(x,v/1e3,'o-',color=color,label=label)
    b.set(xlabel='State input (V)',ylabel='Pedestal (mV)')
    b.legend(frameon=False)
    z=raw(RUN/'chain_filtered_band200.raw')
    t=z['time']*4e5
    theta=np.interp(4.35,t,z['y'])+(t-4.5)*np.interp(3.85,t,z['q'])/2000
    sel=(t>4.396)&(t<4.56)
    for k,name,col in [('directy','Direct',red),('attitude','Buffered RC pair',blue)]:
        c.plot((t[sel]-4.4)*2500,(z[k][sel]-theta[sel])*1e6,color=col,label=name)
    c.set_yscale('symlog',linthresh=10)
    c.set(xlabel='Time from track onset (bench ns)',ylabel='Angle readout error (µV)')
    c.legend(frameon=True,facecolor=paper,edgecolor='none',loc='upper center')
    with (HERE/'summary.csv').open() as f:rows=list(csv.DictReader(f))
    for s,col,dx in [(200,blue,-.1),(500,red,.1)]:
        for i,k in enumerate(['plus',SELECTED[s],'skew1ns','skew10ns']):
            r=next(r for r in rows if int(r['S'])==s and r['case']==k)
            low,high,rms=[float(r[j]) for j in ['min_us','max_us','pooled_us']]
            d.plot([i+dx]*2,[low,high],lw=2,color=col)
            d.plot(i+dx,rms,'o',color=col,label=f'{s}×' if i==0 else None)
    d.set(yscale='log',xticks=range(4),xticklabels=['Long track','Selected','+1 ns','+10 ns'],
          ylabel='Opening RMS (model µs)',ylim=(15,2500))
    d.legend(frameon=False,loc='upper left')
    fig.text(.09,.02,'01–03   LTspice probes at 200×.      04   Reduced model using fitted circuit errors. Dots pool the eight phases. Lines show the range.',color=gray,fontsize=10)
    fig.savefig(HERE/'results.png',dpi=150)
if __name__=='__main__':
    export()
    plot()
