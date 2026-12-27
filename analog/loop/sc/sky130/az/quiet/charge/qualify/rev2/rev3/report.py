from decks import *
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

def summary():
    for file in ('baseline.csv','calibration.csv','loaded.csv'):
        if not (HERE/file).exists():continue
        rows=read(file)
        print(file,len(rows))
        for k in ('before_gain_ppm','scaled_gain_ppm','before_hold_uV','after_hold_uV','before_drift_ppm','after_drift_ppm','before_power_uW','after_power_uW'):
            y=np.array([float(r[k]) for r in rows])
            print(k,round(y.mean() if 'power' in k else np.sqrt(np.mean(y*y)),7))
    a=read('dac.csv')[:1024]
    print('DAC nominal',a[0]['uV'],a[-1]['uV'],max(abs(float(r['inl'])) for r in a))
    for name in ('cell3.cir','cell3b.cir'):
        a=(HERE/name).read_text().splitlines()
        print(name,sum('fet_01v8' in l for l in a),'MOS')

def chart():
    navy='#163754'
    teal='#007D73'
    red='#C2542B'
    slate='#7892A3'
    plt.rcParams.update({'axes.spines.right':False,'axes.spines.top':False,'text.color':navy,
        'axes.titlecolor':navy,'axes.labelcolor':navy,'axes.titleweight':'bold','axes.titlelocation':'left',
        'font.size':10,'axes.titlepad':12})
    fig,ax=plt.subplots(2,2,figsize=(12,8.1))
    fig.subplots_adjust(top=.81,bottom=.11,left=.09,right=.96,wspace=.29,hspace=.64)
    fig.text(.09,.936,'SKY130  /  What the calibration hardware costs',weight='bold',fontsize=19)
    fig.text(.09,.89,'400 kHz  •  0.36 V differential range  •  TT at 1.80 V, 27 °C unless marked  •  single-stage simulations',fontsize=11)
    a=read('macro.csv')
    b=read('sized.csv')
    p=read('physical.csv') if (HERE/'physical.csv').exists() else []
    physical=len(p)==4
    if physical:b=[r for r in p if r['status']=='ok']
    r2=read('../corners.csv')
    ref=[next(r for r in r2 if all(x[k]==r[k] for k in ('corner','V','C','par'))) for x in b]
    def bars(axis,key,title,ylabel):
        xs=np.arange(len(b))
        for g,dx,label,color in [(ref,-.18,'Rev 2',slate),(b,.18,'3B poly' if physical else '3B linear R',teal)]:
            axis.bar(xs+dx,[float(r[key]) for r in g],.34,color=color,label=label)
        axis.set_xticks(xs,[dict(tt='TT',ss='SS cold',fs='FS hot')[r['corner']]+
                          (' + RC' if r['par']=='all' else '') for r in b])
        axis.set_title(title)
        axis.set_ylabel(ylabel)
        axis.legend(frameon=False,loc='upper left',ncol=2,fontsize=9)
        axis.set_ylim(0,axis.get_ylim()[1]*1.21)
    bars(ax[0,0],'power_uW','Supply power at the reset code','µW per stage')
    bars(ax[0,1],'restore_ns','Recovery before the 450 ns deadline','ns to within 100 ppm')
    ax[0,1].axhline(450,color=red,lw=1.4,ls='--')
    ax[0,1].set_ylim(0,570)
    axis=ax[1,0]
    lab=['14','146','365','511']
    for mode,name,col in [('False','Standard',slate),('True','Low Vt',navy),('sized','Sized low Vt',teal)]:
        rows=[r for r in read('selectors.csv') if r['corner']=='ss' and r['p_lvt']==mode and float(r['step_mV'])<50]
        y=[float(r['max_error_uV'])/(float(r['step_mV'])*10) for r in rows]
        axis.semilogy(lab,y,'o-',color=col,label=name)
    axis.set_title('Cold selector error after 680 ns')
    axis.set_ylabel('Worst segment error (% of step)')
    axis.set_xlabel('Selected MIM units per arm')
    axis.axhline(1,color=red,ls='--',lw=1)
    axis.legend(frameon=False,ncol=3,fontsize=8,loc='lower right')
    axis.set_ylim(1e-8,1e3)
    axis=ax[1,1]
    spots=read('spot.csv')
    keys=[('tt','1')]+[('tt_mm',str(i)) for i in range(301,305)]
    for j,(c,s) in enumerate(keys):
        z={r['code']:float(r['uV']) for r in spots if r['corner']==c and r['seed']==s}
        val=z['512']-z['511']
        axis.bar(j,val,color=teal if val>0 else red,width=.55)
        axis.text(j,val+(1.4 if val>0 else -5),f'{val:+.1f}',ha='center')
    axis.axhline(0,color=navy,lw=.8)
    axis.set_ylim(-36,54)
    axis.set_title('Nonlinear poly DAC at the major carry')
    axis.set_ylabel('Code 512 minus code 511 (µV)')
    axis.set_xticks(range(5),['TT','301','302','303','304'])
    axis.set_xlabel('Standalone DAC  /  mismatch seed')
    fig.text(.09,.026,'SS cold = 1.62 V, −40 °C     •     FS hot = 1.98 V, 125 °C     •     RC denotes combined routing and coupling stress.',fontsize=9)
    fig.savefig(HERE/'comparison.png',dpi=150)
if __name__=='__main__':
    export()
    summary()
    chart()
