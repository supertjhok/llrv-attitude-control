"""Render the speed sweep with uncertainty contributions and event histories."""
from var_spice import table,HERE,np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.ticker import FuncFormatter

def main():
    ink,teal,orange,blue,gold='#163447','#006e63','#bb431d','#385c9f','#946209'
    plt.rcParams.update({'text.color':ink,'axes.labelcolor':ink,'axes.titlecolor':ink,
                         'xtick.color':ink,'ytick.color':ink,'font.size':10})
    rows=table('uncertainty.csv')
    x=np.array([int(t['S']) for t in rows])
    def arr(k,src=rows):return np.array([float(t[k]) for t in src])
    fig,ax=plt.subplots(2,2,figsize=(13.5,9.2),facecolor='#f8f6ee')
    fig.subplots_adjust(left=.08,right=.966,bottom=.13,top=.83,wspace=.21,hspace=.54)
    fig.text(.045,.938,'How much do the firing times move?',fontsize=23,weight='bold')
    fig.text(.046,.891,'LLRV   /   Loaded TI op amps     •     230 simulated openings     /     One standard deviation in model time',fontsize=12)
    a,b,c,d=ax.flat
    for axis,title in zip(ax.flat,('Opening spread across boards and runs  /  µs',
                                  'Contributions before phase trim  /  µs',
                                  'Spread by firing number at 200×  /  µs',
                                  'Noise on one board  /  µs')):
        axis.set_title(title,loc='left',pad=10,weight='bold',fontsize=12)
        axis.grid(color='#dae4df')
        axis.set_axisbelow(True)
        axis.spines[:].set_visible(False)
        axis.tick_params(which='both',length=0,pad=5)
    for field,title,color in [('combined','Gain calibrated',orange),('trimmed','Gain and phase calibrated',teal)]:
        valid=(x>=10 if field=='trimmed' else x>=1)
        a.loglog(x[valid],arr(field+'_opening_ms')[valid]*1000,'-o',lw=2.4,color=color,ms=4,label=title)
    for field,title,color in [('bridges','PCB across parts',orange),('small_caps','Small capacitors',blue),
                              ('active_lag','Amplifier lag',teal),('active_dc','Offset and bias',gold),
                              ('calibration','Gain trim',ink)]:
        b.loglog(x,arr(field+'_opening_ms')*1000,'-o',lw=2,color=color,ms=3,label=title)
    h=[r for r in table('event_spread.csv') if r['S']=='200']
    for k,title,color in [('combined','Gain calibrated',orange),('trimmed','Gain and phase calibrated',teal),('noise','Noise only',blue)]:
        c.plot(arr('firing',h),1000*arr(k+'_ms',h),lw=2.2,label=title,color=color)
    c.set_xlim(1,230)
    c.set_xticks([1,50,100,150,200,230])
    c.set_xlabel('Firing number')
    for hz,cut,color in [(4000,800,orange),(2000,200,teal)]:
        h=[r for r in table('ti_noise.csv') if int(r['hz'])==hz and int(r['band_model_Hz'])==cut]
        d.loglog(x,arr('opening_ms',h)*1000,'-o',lw=2.2,ms=4,label=str(cut)+' Hz model bandwidth',color=color)
    for axis in (a,b,d):
        axis.set_xticks(x)
        axis.set_xlim(.85,12000)
        axis.xaxis.set_major_formatter(FuncFormatter(lambda v,_:f'{v/1000:g}k' if v>=1000 else f'{v:g}'))
        axis.set_xlabel('Time scaling')
    b.set_ylim(.25,1.5e4)
    for axis in ax.flat:
        axis.legend(loc='upper left',framealpha=.9,edgecolor='none',fontsize=9,ncol=2 if axis==b else 1)
    fig.text(.045,.039,'RMS across openings except in the firing history. Nominal errors and mean PCB shifts are separate. The rate pair changes to OPA828 at 2,000×.',fontsize=10)
    fig.savefig(HERE/'uncertainty.png',dpi=155)
    plt.close(fig)
if __name__=='__main__':main()
