"""Summaries use the individual source spectra from the periodic adjoint."""
from budget4 import *
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
cases=['ref','clock','settled','final']
grids=[2560,5120,10240]
def data(k):return read(D/k)
def aggregate():
    out=[]
    details=[]
    for case in cases:
        for p in grids:
            name=f'{case}{p}'
            if not (D/(name+'.csv')).exists():continue
            row=data(name+'.csv')[0]
            with np.load(D/(name+'.npz')) as d:
                names,psd,f=d['names'],d['psd'],d['hz']
                groups=np.array([classify(n) for n in names])
                if np.any(groups!=d['group']):
                    summarize(case,p,names,f,psd,float(row['closure']),int(row['rank']),float(row['pss']),ROOT/'runs'/row['orbit'])
            out.extend(data(name+'.csv'))
            if case not in ('settled','final'):continue
            # Rank each physical instance by its total output variance.
            powers=simpson(psd*f,x=np.log(f),axis=1)*1e12
            dev={}
            for name,key,power in zip(names,groups,powers):
                if key=='core':continue
                inst=name.split('.')[2] if name.startswith('onoise.m.') else name
                dev[key,inst]=dev.get((key,inst),0)+power
            for (key,k),power in sorted(dev.items(),key=lambda x:-x[1]):
                details.append(dict(case=case,phases=p,group=key,instance=k,uV2=power,rms_uV=np.sqrt(power)))
    write('bands.csv',out)
    write('instances.csv',details)
    return {(r['case'],int(r['phases']),r['source']):r for r in out}

def chart(d):
    p=max(n for n in grids if all((k,n,'total') in d for k in cases))
    navy,blue,teal,orange='#19384e','#4283ad','#00786b','#ba512b'
    plt.rcParams.update({'axes.spines.right':False,'axes.spines.top':False,'text.color':navy,
        'axes.titlecolor':navy,'axes.labelcolor':navy,'axes.titleweight':'bold','axes.titlelocation':'left',
        'font.size':10,'axes.titlepad':12})
    fig,axes=plt.subplots(2,2,figsize=(12.8,8.7))
    fig.subplots_adjust(top=.825,bottom=.12,left=.09,right=.965,wspace=.27,hspace=.63)
    fig.text(.09,.935,'SKY130  /  Power, reset and sampled noise',weight='bold',fontsize=20)
    fig.text(.09,.89,'400 kHz  •  1.80 V, 27 °C  •  differential output at 0.90 T  •  1.96 Hz to 196 kHz',fontsize=11)
    def pair(ax,x,y1,y2):
        q=np.arange(len(x))
        for i,(y,label,color) in enumerate([(y1,'3B',blue),(y2,'4',teal)]):
            bars=ax.bar(q+(i-.5)*.34,y,width=.34,label=label,color=color)
            ax.bar_label(bars,fmt='%.2f',fontsize=9,padding=3)
        ax.set_xticks(q,x)
        ax.set_ylim(0,max(max(y1),max(y2))*1.28)
        ax.legend(frameon=False,ncol=2,loc='upper left')
    ax=axes[0,0]
    r=[x for x in data('transfer.csv') if x['corner']=='tt' and x['code'] in ('0','512','683','725')]
    pair(ax,[x['code'] for x in r],*[ [float(x[k+'_uW']) for x in r] for k in ('old','new') ])
    ax.set_title('Standalone DAC power by code')
    ax.set_ylabel('Supply power (µW)')
    ax.set_xlabel('10-bit offset word')
    ax=axes[0,1]
    def spread(rows):return abs(np.diff([float(x['first_uV']) for x in rows])[0])
    r1=data('reset.csv')
    r2=data('final4.csv')
    r3=data('equal.csv')
    for j,(label,y,c) in enumerate([('Prior charge',[spread([r for r in r1 if r['label']=='memory']),
          spread([r for r in r2 if r['label']=='warm' and r['corner']=='tt_mm']),spread(r3[2:])],teal),
          ('Startup method',[spread(r1[:2]),spread([r for r in r2 if r['label'] in ('train','op')]),spread(r3[:2])],orange)]):
        ax.semilogy(range(3),y,'o-',color=c,label=label,lw=2)
    ax.set_xticks(range(3),['1 cycle','4 + feedback clear','4 + both clears'])
    ax.set_ylim(1e-5,1e6)
    ax.set_title('First sample spread on mismatch seed 302')
    ax.set_ylabel('Absolute difference (µV)')
    ax.legend(frameon=False,loc='upper right')
    ax=axes[1,0]
    def val(k,key,col='full_uV'):return float(d[k,p,key][col])
    pair(ax,['DAC','Bank','Calibration'],*[[val(k,s) for s in ['DAC','bank','calibration']] for k in ('settled','final')])
    ax.set_title(f'Direct noise contributions at {p:,} phases')
    ax.set_ylabel('Output noise (µV RMS)')
    ax=axes[1,1]
    for k,label,c,marker in [('ref','Rev 2',navy,'o'),('settled','3B',blue,'s'),('final','4',teal,'^')]:
        with np.load(D/f'{k}{p}.npz') as z:
            f=z['hz'];psd=z['psd'].sum(axis=0)
            ax.loglog(f,1e6*np.sqrt(psd),color=c,label=label,marker=marker,markevery=6,ms=4)
            if k=='final':
                cal=z['psd'][np.isin(z['group'],['DAC','bank','registers'])].sum(axis=0)
                ax.loglog(f,1e6*np.sqrt(cal),'--',color=orange,label='4 calibration')
    ax.set_title('Total spectra overlap at this scale')
    ax.legend(frameon=False,ncol=2,fontsize=9)
    ax.set_ylabel('µV / √Hz')
    ax.set_xlabel('Frequency (Hz)')
    fig.text(.09,.028,'Power uses nonlinear poly. Noise uses noisy linear resistors. Calibration includes the ladder, selectors and registers. Variances add.',fontsize=9)
    fig.savefig(D/'comparison.png',dpi=140)

if __name__=='__main__':
    d=aggregate()
    chart(d)
