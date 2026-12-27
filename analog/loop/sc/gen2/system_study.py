"""Estimate long-run timing from circuit-level transfer and aperture checks."""
import csv
from concurrent.futures import ThreadPoolExecutor
from bridge import HERE,RUN,np,save,raw,deck
from chain import cases,SELECTED
from study import assess,kernel,reference,target,solve
from spread import thermal

N=2000
def table(name):
    with (HERE/(name+'.csv')).open() as f:
        return {r['case']:{k:float(v) for k,v in r.items() if k!='case'} for r in csv.DictReader(f)}

def aperture(start,end,mean,linear=0,cubic=0):
    """Piecewise tracking and ramp with matching cycle mean, unity slope."""
    span=end-start
    origin=end-1+(mean-.5*((1-start)**2-(end-1)**2))/(1-span)
    return (start,end,origin,1,linear/(1-span),cubic/(1-span))

def fit(rows,tag,s):
    # Use independent full input and biased cascade probes to estimate average
    # tracking errors. A common odd cubic interpolates two nonzero state points.
    key=tag+str(s)
    biased=('mid' if tag=='plus' else tag+'_bias')+str(s)
    test,mid=rows[key],rows[biased]
    start=dict(cases())[key].get('start',.8)
    end=test['release']
    shift=test['q_mean_uV']*1e-6*N
    err2=(mid['q_mean_uV']*1e-6+.5*shift/N)/.2
    err1=mid['y_mean_uV']*1e-6-.2*shift/N
    cubic=(err1-err2)/.96
    linear=err1-cubic
    gq=1+test['q_increment_err_ppm']*1e-6
    gy=1+mid['y_increment_err_ppm']*1e-6/.2
    return dict(gq=gq,gy=gy,pump=aperture(start,end,shift,linear,cubic))

def models(rows,s):
    names=['plus','tuned','short','shorter','lp10','lp30','w4','filtered','retimed']
    if s==500:names+=['w8','phase']
    for tag in names:
        yield tag,fit(rows,tag,s)
    yield 'ideal_ramp',dict(ramp=True)
    yield 'trim_long',dict(pump=aperture(.8,1.03,0))
    yield 'trim_short',dict(pump=aperture(.94,1.005,0))
    selected=fit(rows,SELECTED[s],s)
    for skew in (-1,1,10):
        yield f'skew{skew}ns',dict(selected,latency=skew*1e-9*N*s)
    for delta in (-25,25):
        yield f'ratio{delta}ppm',dict(selected,gq=selected['gq']*(1+delta*1e-6),
                                    gy=selected['gy']*(1+delta*1e-6))
    for slope in (.95,1.01):
        start,end,origin,_,linear,cubic=selected['pump']
        yield f'slope{slope}',dict(selected,pump=(start,end,origin,slope,linear,cubic))

def simulate(job):
    s,name,kw,phase=job
    d=assess(N,shift=phase,points=25013,**kw)
    assert d['miss']==d['extra']==0
    return dict(case=name,S=s,phase=phase,count=d['openings'],rms_us=d['open_ms']*1e3,
                last_us=d['last_ms']*1e3,width_us=d['width_ms']*1e3,angle_deg=d['angle_deg'])

def mc(job):
    i,mode,s,base=job
    rng=np.random.default_rng(742317+i)
    kw={}
    if mode!='ratios':
        kw={k:v/np.sqrt(2) for k,v in thermal(N).items()}
        kw['rq']=kw['ry']=np.sqrt(1.380649e-23*298.15/(2*220e-12))
    if mode!='thermal':
        q,y=1+rng.uniform(-25e-6,25e-6,2)
        kw['gq'],kw['gy']=q*base['gq'],y*base['gy']
    return simulate((s,mode,dict(base,**kw,seed=742317+i),(i%8)/8))|dict(draw=i)

def study():
    rows=table('chain')
    kernel()
    reference()
    target(25013)
    jobs=[(s,name,kw,i/8) for s in (200,500) for name,kw in models(rows,s) for i in range(8)]
    with ThreadPoolExecutor(max_workers=4) as pool:
        result=list(pool.map(simulate,jobs))
        save(HERE/'timing.csv',result)
        group=[]
        for s,name,kw,phase in jobs:
            if phase:continue
            r=[a for a in result if (a['S'],a['case'])==(s,name)]
            v=np.array([x['rms_us'] for x in r])
            group.append(dict(S=s,case=name,aligned_us=v[0],min_us=min(v),max_us=max(v),
                         pooled_us=np.sqrt(np.mean(v*v)),angle_deg=r[0]['angle_deg'],
                         width_us=r[0]['width_us'],last_us=r[0]['last_us']))
        save(HERE/'summary.csv',group)
        noise=list(pool.map(mc,[(i,k,s,fit(rows,tag,s)) for s,tag in SELECTED.items()
                      for k in ['thermal','ratios','both'] for i in range(32)]))
        save(HERE/'noise.csv',noise)
        for speed in [200,500]:
            for mode in ('thermal','ratios','both'):
                r=[a for a in noise if a['case']==mode and a['S']==speed]
                print(speed,mode,np.sqrt(np.mean([a['rms_us']**2 for a in r])),np.std([a['last_us'] for a in r],ddof=1))
if __name__=='__main__':study()
