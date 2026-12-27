"""Paired numerical error estimates in model microseconds."""
import csv
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from loop import HERE
from sweep import save


def main():
    with (HERE/'mesh_reference.csv').open() as f:
        ref=list(csv.DictReader(f))[-1]
    with (HERE/'mesh.csv').open() as f:
        rows=list(csv.DictReader(f))
    estimates=[]
    for step,trip in sorted({(float(x['limit_us']),float(x['trip_us'])) for x in rows}):
        sel=[r for r in rows if float(r['limit_us'])==step and float(r['trip_us'])==trip]
        if len(sel)!=3:
            raise RuntimeError(f'Incomplete grid point {step} {trip}')
        a={r['case']:float(r['last_error_us']) for r in sel}
        delta=a['bare']-a['lead']
        estimates.append(dict(step_us=step,trip_us=trip,ideal_us=a['ideal'],lead_us=a['lead'],
            bare_us=a['bare'],improvement_ms=float(ref['reduction_ms'])+delta*.001,
            improvement_error_us=delta,lead_minus_ideal_us=(float(ref['lead_s'])-float(ref['ideal_s']))*1e6+
            a['lead']-a['ideal'],max_pickoff_us=max(float(r['raw_pickoff_max_us']) for r in sel)))
    save(HERE/'mesh_paired.csv',estimates)
    ink,teal,orange='#162d41','#00766c','#b94618'
    plt.rcParams.update({'text.color':ink,'xtick.color':ink,'ytick.color':ink,
                         'axes.titlecolor':ink,'axes.labelcolor':ink,'font.size':10})
    fig,(a,b)=plt.subplots(1,2,figsize=(12.5,5.5),facecolor='#f7f6ed')
    fig.subplots_adjust(left=.083,right=.967,bottom=.23,top=.73,wspace=.27)
    fig.text(.05,.904,'What changes when the solver takes smaller steps?',fontsize=20,weight='bold')
    fig.text(.05,.824,'200×   /   Firing 230    •    All times in model units    /    Reference step 31.25 µs',fontsize=12)
    for ax,title in [(a,'Compensated opening time  /  error in µs'),(b,'Improvement from compensation  /  ms')]:
        ax.set_title(title,loc='left',pad=10,fontsize=12,weight='bold')
        ax.grid(color='#dce3e3')
        ax.set_xscale('log')
        ax.spines[:].set_visible(False)
        ax.tick_params(length=0,pad=5,which='both')
        ax.set_xlim(1150,55)
        ax.set_xticks([1000,500,250,125,62.5],['1,000','500','250','125','62.5'])
        ax.set_xlabel('Maximum step (µs)   ·   finer →',labelpad=8)
    for trip,color in [(.2,orange),(.02,teal)]:
        sample=[r for r in estimates if r['trip_us']==trip]
        for ax,key in [(a,'lead_us'),(b,'improvement_ms')]:
            ax.plot([x['step_us'] for x in sample],[x[key] for x in sample],'-o',
                    lw=2.1,ms=6,color=color,label=f'Tripdt {trip:g} µs')
    a.axhline(0,ls='--',lw=1,color=ink)
    a.legend(loc='lower right',frameon=False)
    b.axhline(float(ref['reduction_ms']),ls='--',lw=1.3,color=ink,label='Fixed-step reference')
    b.ticklabel_format(axis='y',useOffset=False)
    b.legend(frameon=False,loc='upper right')
    fig.text(.05,.045,'Negative error means an early opening. The right panel magnifies small differences around 8.44 ms. Each point compares matched circuits.',fontsize=10)
    fig.savefig(HERE/'mesh.png',dpi=160)
    plt.close(fig)


if __name__=='__main__':
    main()
