"""Create the clock-versus-error plot and a Pareto table from the local CSVs."""
import csv
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.ticker import FuncFormatter
from sweep import save
from optimize import METRICS

ROOT=Path(__file__).resolve().parent


def read(name,**filters):
    with (ROOT/(name+'.csv')).open() as f:
        return [r for r in csv.DictReader(f) if all(r[k]==str(v) for k,v in filters.items())]


def vals(rows,k):
    return np.array([float(r[k]) for r in rows])


def frontier(rows):
    # Three independent quantities of interest. Rate and width are retained for inspection.
    m=np.column_stack([vals(rows,k) for k in ('bench_s','angle_rms_deg','firing_rms_ms')])
    return [r for r,x in zip(rows,m) if not (np.all(m<=x,axis=1)&np.any(m<x,axis=1)).any()]


def main():
    ink,teal,orange,blue='#162d41','#00766c','#b94618','#365ca3'
    plt.rcParams.update({'text.color':ink,'axes.labelcolor':ink,'axes.titlecolor':ink,
                         'xtick.color':ink,'ytick.color':ink,'font.size':10})
    fig,((a,b),(c,d))=plt.subplots(2,2,figsize=(13,8.65),facecolor='#f7f6ed')
    fig.subplots_adjust(left=.086,right=.964,bottom=.131,top=.82,wspace=.24,hspace=.54)
    fig.text(.045,.937,'Speed, phase drift and the cost of a faster solve',fontsize=22,weight='bold')
    fig.text(.046,.89,'LLRV   /   100 model seconds     •     230 valve openings     /     64 randomized runs per configuration',fontsize=12)
    for ax,title in zip((a,b,c,d),('Firing 230  /  accumulated bench delay, µs',
                                   'Opening error at 200×  /  model ms RMS',
                                   'Attitude error  /  degrees RMS','Opening error  /  model ms RMS')):
        ax.set_title(title,fontsize=12,weight='bold',loc='left',pad=10)
        ax.spines[:].set_visible(False)
        ax.tick_params(length=0,pad=5,which='both')
        ax.grid(color='#dce3e3')
        ax.set_axisbelow(True)
    lag=read('delay',amp='OPA189',R_ohm=20000)[2:]
    s=vals(lag,'S')
    for key,color,style,label in [('last_ms',ink,'-','Full circuit'),('constant_lag_ms',teal,'--','Fixed feedback lags'),
                                  ('rc_only_ms',orange,'-','RC alone'),('gbw_only_ms',blue,'-','Bandwidth alone')]:
        a.semilogx(s,1000*vals(lag,key)/s,style,color=color,lw=2.1,marker='o' if style=='-' else None,
                   ms=4,label=label)
    a.set_ylim(0,148)
    a.legend(loc='center right',fontsize=8.5,ncol=2,frameon=False)
    a.set_xlabel('Time scaling  ·  OPA189, 20 kΩ, nominal')
    a.set_xticks([5,20,100,500,2000,10000])
    tick=FuncFormatter(lambda v,_:f'{v:g}×')
    a.xaxis.set_major_formatter(tick)
    a.set_xlim(4.7,11000)
    for goal,color,label in [('baseline',orange,'Previous design'),('balanced',teal,'Compensated')]:
        r=read('tradeoff',goal=goal)
        x=vals(r,'S')
        for ax,key in [(c,'angle_rms_deg'),(d,'firing_rms_ms')]:
            ax.loglog(x,vals(r,key),color=color,marker='o',ms=4,lw=2,label=label)
        e=read('optimized_firings',goal=goal,S=200)
        b.plot(vals(e,'firing'),vals(e,'opening_rms_ms'),color=color,lw=2.3,label=label)
    b.set_xlabel('Firing number')
    b.set_xlim(1,230)
    b.set_xticks([1,50,100,150,200,230])
    b.legend(frameon=False,loc='upper left')
    wider=read('stress',case='wide')
    for ax,key in [(c,'angle_rms_deg'),(d,'firing_rms_ms')]:
        ax.loglog(vals(wider,'S'),vals(wider,key),color=blue,ls=':',lw=2,marker='^',ms=5,label='Wider tolerances')
        ax.set_xlabel('Time scaling  ·  faster →')
        ax.set_xticks([1,5,20,100,500,2000,10000])
        ax.xaxis.set_major_formatter(tick)
        ax.yaxis.set_major_formatter(FuncFormatter(lambda x,_:f'{x:g}'))
        ax.set_xlim(.9,11500)
        ax.axvspan(50,100,color=teal,alpha=.08)
        ax.legend(frameon=False,fontsize=8.5,loc='upper left')
    fig.text(.045,.031,'Shaded band: 50–100× (2–1 s on the bench). Blue points use 32 separate trials with ±20% unity frequency and ±0.5 pF capacitance uncertainty.'.replace('Shaded band:','Shading marks'),fontsize=10)
    fig.savefig(ROOT/'tradeoff.png',dpi=160)
    plt.close(fig)
    save(ROOT/'frontier.csv',frontier(read('tradeoff',goal='balanced')))


if __name__=='__main__':
    main()
