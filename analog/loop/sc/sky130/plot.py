"""Generate summaries from checked-in data without a PDK installation."""
from chip import ROOT,np,csv,write
import matplotlib.pyplot as plt
def records(name):
    with (ROOT/(name+'.csv')).open() as f:return list(csv.DictReader(f))
def pooled():
    rows=records('projection')
    out=[]
    for s in ['200','500']:
        for k in dict.fromkeys(row['case'] for row in rows):
            sel=[r for r in rows if r['case']==k and r['S']==s]
            rms=lambda v:np.sqrt(np.mean([float(r[v])**2 for r in sel]))
            out.append(dict(S=s,case=k,runs=len(sel),opening_us=rms('rms_us'),angle_deg=rms('angle_deg'),
                            width_us=rms('width_us'),min_count=min(int(r['count']) for r in sel),
                            max_count=max(int(r['count']) for r in sel),
                            max_unmatched=max(int(r['miss'])+int(r['extra']) for r in sel)))
    write('summary.csv',out)
    return {(r['case'],int(r['S'])):r['opening_us'] for r in out}
def plot():
    rr=pooled()
    ink,green,red,gray,bg='#162f42','#087e75','#b74429','#53657a','#faf9f4'
    fig,axs=plt.subplots(2,2,figsize=(13,8.7),facecolor=bg)
    fig.subplots_adjust(.08,.106,.966,.86,hspace=.52,wspace=.32)
    fig.text(.08,.945,'SKY130   /   What survives a clock cycle?',fontsize=21,weight='bold',color=ink)
    fig.text(.08,.898,'Differential pitch computer    ·    1.8 V    ·    2,000 updates per model second    ·    Local ngspice 47+',color=gray,fontsize=12)
    a,b,c,d=axs.flat
    for ax,title in zip(axs.flat,['01    Correlated double sampling','02    Common-mode disturbance','03    Stored-state drift after compensation','04    Firing error over the 100 s maneuver']):
        ax.set_facecolor(bg)
        ax.set_title(title,loc='left',fontsize=12,pad=10,color=ink,weight='bold')
        ax.grid(axis='y',color='#d5dedb',lw=.7)
        ax.set_axisbelow(True)
        ax.spines[:].set_visible(False)
        ax.tick_params(length=0,pad=5,labelcolor=gray)
    t,q,h,y,hy,cm=np.loadtxt(ROOT/'waveform.csv',skiprows=1,delimiter=',').T
    a.plot(t,q,c=red,lw=1.7,label='OTA differential state')
    a.plot(t,h,c=green,lw=1.3,ls='--',label='CDS output')
    for k in [0,1]:
        a.axvspan(.29+k,.47+k,color=red,alpha=.11)
        a.axvspan(.85+k,.95+k,color=green,alpha=.13)
    a.set(xlabel='Clock periods after update 250',ylabel='Normalized pitch rate',xlim=(0,2))
    a.legend(loc='lower center',ncol=2,fontsize=9,frameon=True,facecolor=bg,bbox_to_anchor=(.5,-.02))
    t,off,on=np.loadtxt(ROOT/'common_mode.csv',skiprows=1,delimiter=',').T
    for name,v,col in [('CMFB off',off,red),('CMFB on',on,green)]:
        b.plot((t-2.7)*2.5,(v-.9)*1000,c=col,lw=1.6,label=name)
    b.set(xlabel='Bench time from 10 µA pulse (µs)',ylabel='Common mode − 0.9 V (mV)',xlim=(-.2,2.8))
    b.legend(frameon=False,fontsize=9)
    for stage,col,label in [('q',green,'Rate'),('y',red,'Angle')]:
        for s,style in [('200','-'),('500','--')]:
            rs=[r for r in records('steady') if r['stage']==stage and r['S']==s and int(r['cycle'])>142]
            means=[np.mean([float(r['drift_ppm']) for r in rs if float(r['x'])==x]) for x in [.2,.6,1]]
            c.plot([.2,.6,1],means,marker='o',ls=style,lw=1.6,c=col,label=label+' '+s+'×')
    c.axhline(0,c=ink,lw=.7)
    c.set(xlabel='Stored state (normalized)',ylabel='Drift per update (ppm)',xticks=[.2,.6,1])
    c.legend(frameon=False,fontsize=8,ncol=2,loc='lower left')
    for i,(label,col,s) in enumerate([('200×',green,200),('500×',red,500)]):
        v=[54.9 if s==200 else 70.3,rr['no_cds',s],rr['fixed_trim',s],rr['thermal',s]]
        d.bar(np.arange(len(v))+(i-.5)*.34,v,width=.32,color=col,label=label)
    d.set(yscale='log',xticks=range(4),xticklabels=['Gen 2','No CDS','SKY130 CDS','With kT/C'],ylabel='Opening RMS (model µs)',ylim=(20,6000))
    d.legend(frameon=False,fontsize=9)
    fig.text(.08,.025,'01–03   Direct device simulations.    04   Sampled-model projections. The kT/C scenario includes assumed differential packet and read noise.',fontsize=9,color=gray)
    fig.savefig(ROOT/'performance.png',dpi=155)
if __name__=='__main__':plot()
