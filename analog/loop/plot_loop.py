"""Regenerate the local comparison figure from the sweep data."""
import csv
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.ticker import FuncFormatter

ROOT = Path(__file__).resolve().parent
def load(name):
    with (ROOT/(name+'.csv')).open() as f:
        return list(csv.DictReader(f))


def vals(rows,key):
    return np.array([float(r[key]) for r in rows])


def draw():
    rows = [r for r in load('summary') if r['mode']=='both']
    pulses = [r for r in load('feedback_firings') if r['S']=='200']
    samples = [r for r in load('trajectories') if r['S']=='1000' and r['amp']=='OPA828']
    ink,teal,orange,blue,muted = '#192f40','#00756c','#c35120','#315fa5','#5c6f79'
    plt.rcParams.update({'text.color':ink,'xtick.color':muted,'ytick.color':muted,
                        'axes.titlecolor':ink,'axes.labelcolor':ink,'font.size':10})
    fig,((a,b),(c,d))=plt.subplots(2,2,figsize=(13,8.4),facecolor='#f8f6ee')
    fig.subplots_adjust(left=.083,right=.963,bottom=.14,top=.815,wspace=.235,hspace=.54)
    fig.text(.045,.933,'How the firing sequence drifts',fontsize=22,weight='bold')
    fig.text(.046,.89,'LLRV    /    Closed-loop pitch     •     100 model seconds     /     230 valve openings     /     64 trials per design',fontsize=12)
    for ax,title in zip((a,b,c,d),('Attitude error  /  RMS degrees','Opening delay at 200×  /  model ms',
                                  'Pitch near the end of the run at 1,000×  /  degrees',
                                  'Final firing at 200×  /  model ms after reference')):
        ax.set_title(title,fontsize=12,weight='bold',loc='left',pad=10)
        ax.spines[:].set_visible(False)
        ax.tick_params(which='both',length=0,pad=6)
        ax.grid(color='#dce4e5',lw=.8)
        ax.set_axisbelow(True)
    for name,color in [('OPA140',blue),('OPA189',teal),('OPA828',orange)]:
        group=[r for r in rows if r['summer']==r['integrator']==name]
        a.loglog(vals(group,'S'),vals(group,'angle_rms_deg'),'-o',ms=4,color=color,label=name)
    a.set_xticks([1,5,20,100,500,2000,10000])
    a.xaxis.set_major_formatter(FuncFormatter(lambda v,_:f'{v:g}×'))
    a.yaxis.set_major_formatter(FuncFormatter(lambda v,_:f'{v:g}'))
    a.legend(frameon=False,loc='upper left')
    a.set_xlabel('Time scaling  ·  20 kΩ feedback')
    for i,(name,rf) in enumerate([('OPA189','20000'),('OPA828','20000'),
                                  ('OPA189','4990'),('OPA828','4990')]):
        g=[r for r in pulses if r['amp']==name and r['rf_ohm']==rf]
        color=teal if name=='OPA189' else orange
        x,avg,sd=vals(g,'firing'),vals(g,'open_ms'),vals(g,'open_sd_ms')
        label=f'{name}   {float(rf)/1000:g} kΩ'
        b.plot(x,avg,'-' if i<2 else '--',label=label,color=color,lw=1.8)
        b.fill_between(x,avg-sd,avg+sd,color=color,alpha=.14)
        d.barh(3-i,avg[-1],.48,color=color,alpha=1 if i<2 else .72)
        d.errorbar(avg[-1],3-i,xerr=sd[-1],fmt='none',capsize=5,color=ink)
        d.text(avg[-1]+1,3-i,f'{avg[-1]:.2f}',va='center',weight='bold')
    b.set_xlim(1,230)
    b.set_xticks([1,50,100,150,200,230])
    b.set_ylim(-.5,28)
    b.set_xlabel('Firing number  ·  shaded bands show ±1 SD')
    b.legend(frameon=False,fontsize=8,loc='upper left')
    t=vals(samples,'t_s')
    y=vals(samples,'ref_deg')
    c.plot(t,y,color=ink,lw=1.8,label='MIT reference')
    c.plot(t,y+vals(samples,'mean_error_deg'),color=orange,lw=2,label='OPA828 mean')
    c.set_xlim(97.5,100)
    c.set_ylim(5.52,5.96)
    c.legend(frameon=False,ncol=2,fontsize=9,loc='upper center')
    c.set_xlabel('Model seconds  ·  20 kΩ feedback')
    d.set_yticks([3,2,1,0],['189  /  20 kΩ','828  /  20 kΩ','189  /  4.99 kΩ','828  /  4.99 kΩ'])
    d.set_xlim(0,30)
    d.set_xlabel('Mean delay  ·  bars at tips show ±1 SD')
    fig.text(.043,.031,'The late oscillation retains much of its shape. At high speed, comparing at the same instant mainly measures the timing shift.',fontsize=11)
    fig.savefig(ROOT/'timing.png',dpi=160)
    plt.close(fig)


if __name__=='__main__':
    draw()
