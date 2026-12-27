"""Single cell. One run per die keeps device draws identical across stimuli."""
from scipy.integrate import trapezoid
from devices import *
from itertools import product
import re

def bench(corner,v,temp,par,seed,fine,relax=False,early=.08):
    from dataclasses import replace
    a=replace(cfg,early=early).deck(cycles=32,refine=fine,pre=1)
    if relax:
        a.insert(a.index('.control'),'.option reltol=2e-5 vntol=1e-6 abstol=1e-11')
    if relax=='sparse':
        a.insert(a.index('.control'),'.option sparse')
    if relax=='charge':
        a.insert(a.index('.control'),'.option chgtol=1e-14 trtol=10 reltol=5e-5')
    def steps(vals):
        return 'PWL('+' '.join(f'{t/F:.12g} {v:.12g}' for t,v in vals)+')'
    for i,l in enumerate(a):
        if l.startswith(('Vvin','Vpre')):
            sign=.18 if l.split()[0][-1]=='p' else -.18
            times=([(0,0),(3,0),(3.05,1),(8,1),(8.05,-1),(13,-1),(13.05,0)] if l.startswith('Vvin')
                   else [(0,0),(15.63,0),(15.8,-1),(24.63,-1),(24.8,1)])
            a[i]=' '.join(l.split()[:3])+' '+steps([(t,sign*x) for t,x in times])
        if l.startswith('wrdata '):
            a.insert(i+1,'print @c.xcapfp.c1[capacitance] @c.xcapsp.c1[capacitance] @c.xcapsm.c1[capacitance]')
    return convert(a,corner,v,temp,par)

def trial(job,modify=None):
    corner,v,temp,par,seed,fine=job[:6]
    early=job[7] if len(job)>7 else .08
    row=dict(corner=corner,V=v,C=temp,par=par,seed=seed,steps=fine,status='ok')
    if len(job)>6:row.update(relaxed=job[6],advance_ns=round(early/F*1e9))
    try:
        deck=bench(*job)
        msg,data=spice(deck if modify is None else modify(deck),seed)
        t=data[:,0]*F
        if t[-1]<32:raise ValueError('incomplete')
        x=(data[:,1]-data[:,2])/.36
        cm=(data[:,1]+data[:,2])/2
        y=np.interp(np.arange(32)+.90,t,x)
        pos=np.diff(y[4:8]).mean()
        neg=np.diff(y[9:13]).mean()
        plus=np.diff(y[19:24]).mean()
        minus=np.diff(y[27:32]).mean()
        d=(y[19:23].mean()-y[27:31].mean())/2
        slope=.5*(plus-minus)/d
        offset=plus-slope*y[19:23].mean()
        def recover(i):return settled(t,x,i,.43-early,.499,y[i-1],1e-4)
        def packet(i):return settled(t,x,i,.56,.9,y[i],5e-6)
        def read(key):return float(re.search(r'@c.xcap'+key+r'.c1\[capacitance\]\s+=\s+(\S+)',msg)[1])
        return dict(row,cf_pF=read('fp')*1e12,csp_fF=read('sp')*1e15,csm_fF=read('sm')*1e15,
                    gain_ppm=((pos-neg)*1000-1)*1e6,zero_uV=(pos+neg)*.18e6,
                    drift_ppm=slope*1e6,hold_offset_uV=offset*.36e6,halfspan=d,
                    cm_V=np.interp(31.9,t,cm),pre_ppm=max(abs(np.interp(i+.499,t,x)-y[i-1]) for i in (23,31))*1e6,
                    restore_ns=np.max([recover(23),recover(31)]),packet_ns=np.max([packet(7),packet(12)]),
                    power_uW=-v*1e6*trapezoid(data[:,6],t)/np.ptp(t))
    except Exception as exc:
        print('ERROR',job,str(exc)[:500],flush=True)
        return dict(row,status=type(exc).__name__)

def launch(name,jobs):
    with ThreadPoolExecutor(10) as pool:
        rows=list(pool.map(trial,jobs))
    first=next(r for r in rows if r['status']=='ok')
    write(name,[dict.fromkeys(first,'')|r for r in rows])
    print(name,len(rows),first,flush=True)

if __name__=='__main__':
    if 'test' in sys.argv:
        for j in [('tt',1.8,27,'base',1,500),('tt_mm',1.8,27,'base',17,500)]:print(trial(j))
    else:
        launch('parasitics.csv',[('tt',1.8,27,s,1,n) for s in ('base','plate','bus','route','feed','bridge','all') for n in (500,1000)])
        launch('pvt.csv',list(product(('tt','ss','ff','sf','fs'),(1.62,1.8,1.98),(-40,27,125),['base'],[1],[500]))+
               [(co,1.8,27,'base',1,500) for co in ('ll','hh','lh','hl')])
        launch('mismatch.csv',[('tt_mm',1.8,27,'base',s,500) for s in range(301,365)])
