"""Deterministic experiments. Isolate input slope, memory, pedestal and offset."""
from scipy.integrate import trapezoid
from cell import *
from concurrent.futures import ThreadPoolExecutor
import sys
DESIGNS={'normal':dict(cds=False),'cds':dict(fw=1),
         'q':dict(fw=1.03,dummy=.42/1.03),'y':dict(fw=1.05,dummy=.42/1.05)}
def job(args):
    key,params=args
    try:
        t,d,c,z=trace(**params)
        n=params.get('n',2000)
        i=np.arange(params.get('cycles',12))
        y=np.interp(i+.9,t,d)
        a=np.interp(i+.48,t,d)
        idx=t>=3
        cur=z['i(Vsup)']
        late=np.diff(y)[3:]
        return dict(case=key,clock=params.get('f',4e5),level=params.get('level',1),pre=params.get('pre',0),
            vos_mV=params.get('vos',0)*1e3,corner=params.get('corner','tt'),temp=params.get('temp',27),
            first=y[0],last=y[-1],increment=late.mean(),inc_sd=late.std(),
            retention_ppm=(late/y[3:-1]).mean()*1e6 if params.get('pre',0) else 0,
            reset_mV=1e3*SCALE*a[-1],cm_at_read_V=np.interp(i[-1]+.9,t,c),
            cm_min_V=c[idx].min(),cm_max_V=c[idx].max(),power_uW=-1.8e6*trapezoid(cur[idx],t[idx])/(t[-1]-t[idx][0]),
            read_change_uV=(y[-1]-np.interp(i[-1]+.84,t,d))*SCALE*1e6)
    except Exception as e:
        print(key,str(e)[-180:],flush=True)
        return None
def jobs():
    for s in [200,500]:
        for name,design in DESIGNS.items():
            for case,kw in [('gain',{}),('zero',dict(level=0)),('offset',dict(level=0,vos=.001)),
                            ('low',dict(level=0,pre=.2)),('high',dict(level=0,pre=1)),
                            ('mid',dict(level=0,pre=.6)),('negative',dict(level=-1))]:
                yield f'{name}_{s}_{case}',dict(design,f=2000*s,cycles=9,**kw)
    for name in ['q','y']:
        for case,kw in [('ss',dict(corner='ss')),('ff',dict(corner='ff')),('hot',dict(temp=80)),
                        ('cold',dict(temp=-20)),('fine',dict(fine=True)),('stray',dict(cp=30,fbpar=500)),
                        ('skew',dict(skew=.002)),('fast',dict(f=2e6))]:
            for test,opts in [('gain',{}),('hold',dict(level=0,pre=.2 if name=='q' else 1)),('zero',dict(level=0))]:
                yield f'{name}_{case}_{test}',dict(DESIGNS[name],cycles=9,**kw,**opts)
    for name in ('q','y'):
        for f in (400000,1000000):
            for case,kw in [('gain',{}),('zero',dict(level=0)),('offset',dict(level=0,vos=.001)),
                            ('low',dict(level=0,pre=.2)),('mid',dict(level=0,pre=.6)),('high',dict(level=0,pre=1))]:
                yield f'{name}_read{f//2000}_{case}',dict(DESIGNS[name],read=True,cycles=9,f=f,**kw)
    for cm in (True,False):
        yield ('cm_on' if cm else 'cm_off'),dict(DESIGNS['q'],level=0,cmkick=10,cm=cm,cycles=6)
    for v in ['base','equiv']:
        for name in ['normal','q']:
            yield name+'_'+v,dict(DESIGNS[name],cycles=7,variant=v)
def sweep():
    todo=list(jobs())
    with ThreadPoolExecutor(5) as p:
        results=[]
        for i,r in enumerate(p.map(job,todo)):
            if r:results.append(r)
            if i%15==14:print(i+1,len(results),flush=True)
    write('probes.csv',results)
    print(len(results),'of',len(todo))
    if len(results)!=len(todo):raise RuntimeError('Incomplete sweep')
if __name__=='__main__':sweep()
