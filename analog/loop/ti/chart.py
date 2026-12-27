"""Generate the local TI phase and pulse plots from measured simulation results."""
from macro import HERE, csv, np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.ticker import FuncFormatter


def data(stem,**kw):
    with (HERE/(stem+'.csv')).open() as f:
        return [r for r in csv.DictReader(f) if all(r[k]==str(v) for k,v in kw.items())]


def col(rows,k):
    return np.array([float(x[k]) for x in rows])


def main():
    ink,teal,orange,blue='#193141','#007567','#be4a21','#395eac'
    plt.rcParams.update({'text.color':ink,'axes.labelcolor':ink,'axes.titlecolor':ink,
                         'xtick.color':ink,'ytick.color':ink,'font.size':10})
    fig,ax=plt.subplots(2,2,figsize=(13,8.6),facecolor='#f8f6ee')
    fig.subplots_adjust(left=.084,right=.965,bottom=.13,top=.81,wspace=.24,hspace=.53)
    fig.text(.045,.934,'Phase compensation with TI macromodels',fontsize=23,weight='bold')
    fig.text(.046,.892,'LLRV  /  Closed-loop pitch     •     200×, OPA189 on all four stages for the upper panels     /     230 openings',fontsize=11)
    a,b,c,d=ax.flat
    for axis,title in zip(ax.flat,('Opening shift from matched ideal  /  model ms',
                                  'Error in pulse width  /  model µs',
                                  'Rate path  /  equivalent delay in bench ns',
                                  'Angle path  /  equivalent delay in bench ns')):
        axis.set_title(title,loc='left',pad=10,weight='bold',fontsize=12)
        axis.grid(color='#dce5e3')
        axis.set_axisbelow(True)
        axis.spines[:].set_visible(False)
        axis.tick_params(which='both',length=0,pad=6)
        axis.axhline(0,color=ink,lw=.7)
    for case,label,color in [('bare','No lead capacitors',orange),('original','One-pole values',blue),
                             ('tuned','TI-adjusted values',teal)]:
        e=data('events',name='200',case=case,limit_us=125)
        assert len(e)==230
        a.plot(col(e,'firing'),col(e,'opening_ms'),lw=2.3,color=color,label=label)
        b.plot(col(e[:-1],'firing'),col(e[:-1],'width_ms')*1000,lw=1.5,color=color)
        r=sorted([x for x in data('phase',case=case) if '_' not in x['name']],key=lambda v:int(v['S']))
        for axis,k in [(c,'q_ns'),(d,'angle_ns')]:
            g=[x for x in r if int(x['S'])>=10]
            axis.semilogx(col(g,'S'),col(g,k),'-o',color=color,lw=2,ms=4)
    for axis in (a,b):
        axis.set_xlim(1,230)
        axis.set_xticks([1,50,100,150,200,230])
        axis.set_xlabel('Firing number')
    a.legend(frameon=False,loc='upper left',fontsize=9)
    for axis in (c,d):
        axis.set_xticks([10,20,50,100,200,500,1000,2000,5000,10000])
        axis.set_xlim(9,11500)
        axis.xaxis.set_major_formatter(FuncFormatter(lambda v,_:f'{v/1000:g}k' if v>=1000 else f'{v:g}'))
        axis.set_xlabel('Time scaling  ·  AC analysis at 1.162 × S Hz')
    fig.text(.046,.035,'Lower panels use the selected hardware at each speed. The rate stages change from OPA189 to OPA828 at 2,000×. Negative delay means phase lead.',fontsize=10)
    fig.savefig(HERE/'ti_results.png',dpi=160)
    plt.close(fig)

    fig,axes=plt.subplots(2,2,figsize=(13,8.3),facecolor='#f8f6ee')
    fig.subplots_adjust(left=.087,right=.963,bottom=.128,top=.805,wspace=.24,hspace=.46)
    fig.text(.045,.93,'Accuracy across four decades of time scaling',fontsize=22,weight='bold')
    fig.text(.046,.882,'LLRV  /  TI macromodels     •     100 model seconds     /     Common 1 ms maximum model step     /     Nominal components',fontsize=11)
    for axis,(field,title,mult) in zip(axes.flat,[
            ('opening_rms_ms','Valve opening RMS  /  model ms',1),
            ('width_rms_ms','Pulse width RMS  /  model µs',1000),
            ('angle_rms_deg','Attitude RMS  /  degrees',1),
            ('rate_rms_deg_s','Pitch rate RMS  /  degrees per model second',1)]):
        axis.set_title(title,loc='left',pad=10,weight='bold',fontsize=12)
        axis.grid(color='#dce5e3')
        axis.set_axisbelow(True)
        axis.spines[:].set_visible(False)
        axis.tick_params(which='both',length=0,pad=6)
        for case,label,color in [('bare','No lead capacitors',orange),('original','One-pole values',blue),
                                 ('tuned','TI-adjusted values',teal)]:
            r=sorted([x for x in data('closed_loop',case=case,limit_us=1000) if '_' not in x['name']],key=lambda v:int(v['S']))
            assert len(r)==13
            axis.loglog(col(r,'S'),col(r,field)*mult,'-o',label=label,color=color,lw=2,ms=4)
            fine=[x for x in data('closed_loop',case=case,limit_us=250) if '_' not in x['name']]
            axis.scatter(col(fine,'S'),col(fine,field)*mult,marker='D',s=35,facecolors='white',
                         edgecolors=color,linewidths=1.4,zorder=5)
        axis.set_xticks(col(r,'S'))
        axis.set_xlim(.85,12000)
        axis.xaxis.set_major_formatter(FuncFormatter(lambda v,_:f'{v/1000:g}k' if v>=1000 else f'{v:g}'))
        axis.set_xlabel('Time scaling')
    axes[0,0].legend(loc='upper left',frameon=False,fontsize=9)
    fig.text(.046,.033,'Diamonds show the 250 µs step check on the same hardware. At 1,000× the coarse run understates the remaining error after retuning.',fontsize=10)
    fig.savefig(HERE/'speed.png',dpi=160)
    plt.close(fig)


if __name__=='__main__':
    main()
