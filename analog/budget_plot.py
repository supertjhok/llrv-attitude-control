"""Tradeoffs for the finite-time pitch calibration task."""
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.ticker import FuncFormatter


def draw(top, paired, folder, args):
    ink, teal, orange, blue, bg = '#172d41', '#007669', '#bd501a', '#325ca2', '#f8f6ed'
    plt.rcParams.update({'text.color':ink,'axes.labelcolor':ink,'axes.titlecolor':ink,
                         'xtick.color':ink,'ytick.color':ink,'font.size':10})
    fig, axes = plt.subplots(2,2,figsize=(13,8.5),facecolor=bg)
    fig.subplots_adjust(left=.083,right=.965,bottom=.14,top=.812,wspace=.24,hspace=.51)
    fig.text(.045,.935,'How fast should the analog computer run?',fontsize=21,weight='bold')
    fig.text(.046,.891,f'BELL  IV-39    /    PITCH     •     4 model seconds    /    ±10 V design window    /    '
             f'{args.ppm:g} ppm per stage    /    {args.bw:g} S Hz readout    /    {args.leakage:g} s insulation')
    xs = [r['speed'] for r in top]
    def line(ax, key, color, label, data=top, style='-'):
        ax.plot(xs, [r[key] for r in data], style, label=label, lw=2, color=color,
                marker='o', ms=4)
    for ax, title in zip(axes.flat,['Accuracy at the 7.1625 V endpoint','Single-run error contributions  /  µV',
                                    'Single-run output noise  /  µV RMS','Single-run dynamic range  /  dB']):
        ax.set_title(title,loc='left',weight='bold',pad=10)
        ax.set_facecolor('white')
        ax.set_xscale('log')
        ticks = [x for x in (.1,1,10,100,1000,10000,100000) if xs[0] <= x <= xs[-1]]
        if len(ticks) < 2:
            ticks = xs[::max(1,len(xs)//5)]
        ax.set_xticks(ticks)
        ax.set_xlim(xs[0]*.87,xs[-1]*1.15)
        ax.xaxis.set_major_formatter(FuncFormatter(lambda v,_: f'{v:g}×'))
        ax.grid(which='major',color='#dfe5e6')
        ax.spines[:].set_visible(False)
        ax.tick_params(which='both',length=0,pad=5)
    a,b,c,d = axes.flat
    a.axhline(args.bits,color=ink,lw=.95,ls=':',label=f'{args.bits:g}-bit goal')
    line(a,'bits',teal,'Single solve')
    line(a,'zeroed_bits',orange,'Paired solves',paired,'--')
    a.set_ylabel('Bits')
    b.set_yscale('log')
    line(b,'dynamic_uV',orange,'Dynamics')
    line(b,'trim_uV',blue,'Gain trim')
    b.plot(xs,[r['bias_uV']+r['offset_uV'] for r in top],color=teal,lw=2,marker='o',ms=4,label='DC')
    c.set_yscale('log')
    line(c,'rms_uV',ink,'Total')
    line(c,'resistor_uV',orange,'Resistors')
    line(c,'reset_uV',blue,'Reset')
    line(d,'range_dB',teal,'3σ noise floor')
    line(d,'dc_range_dB',orange,'DC + 3σ floor')
    for ax in axes.flat:
        ax.legend(loc='upper center',ncol=3,frameon=False,fontsize=9,bbox_to_anchor=(.5,-.14))
    fig.text(.045,.035,'S = model seconds per bench second. Each point uses the best screened design for accuracy at that speed. '
             'Paired runs take twice as long at equal S.',fontsize=10)
    fig.savefig(folder/'speed.png',dpi=160)
    plt.close(fig)
