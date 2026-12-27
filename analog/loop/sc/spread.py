"""Conditional uncertainty budgets, not specifications for a switch or board."""
from study import np,solve,assess,save,HERE,kernel,reference,target,ThreadPoolExecutor
from circuit import csv

def caps(n):
    return np.array([1e-8/n,1e-8*(1.8/np.pi)/n]),np.array([4e-9,1e-8])

scale=np.array([.5,np.pi/3.6])

def thermal(n):
    cs,cf=caps(n)
    kt=1.380649e-23*298.15
    a,b=scale*np.sqrt(2*kt*cs)/cf
    c,d=scale*np.sqrt(kt/cf)
    return dict(nq=a,ny=b,iq=c,iy=d,rq=np.sqrt(kt/1e-9),ry=np.sqrt(kt/1e-9))

def draw(args):
    n,ramp,mode,i=args
    seed=71923+i
    rng=np.random.default_rng(seed)
    kw=thermal(n) if mode in ('thermal','both') else {}
    if mode in ('ratios','both'):
        gq,gy=1+rng.uniform(-25,25,2)*1e-6
        kw.update(gq=gq,gy=gy)
    return assess(n,ramp=ramp,seed=seed,points=20011,**kw)

def spread():
    kernel()
    reference()
    target(20011)
    rows=[]
    with ThreadPoolExecutor(max_workers=4) as pool:
        for n in (500,1000,2000,4000):
            for ramp in (False,True):
                nominal=assess(n,ramp=ramp,points=20011)
                for mode in ('thermal','ratios','both'):
                    group=list(pool.map(draw,[(n,ramp,mode,i) for i in range(32)]))
                    def v(key):return np.array([r[key] for r in group])
                    rows.append(dict(N=n,read='ramp' if ramp else 'lead',mode=mode,draws=len(group),
                        match_issues=sum(v('miss')+v('extra')),count_230=sum(v('openings')==230),
                        nominal_ms=nominal['open_ms'],opening_rms_ms=np.sqrt(np.mean(v('open_ms')**2)),
                        median_ms=np.median(v('open_ms')),max_ms=max(v('open_ms')),
                        last_std_ms=v('last_ms').std(ddof=1),last_mean_ms=v('last_ms').mean(),
                        angle_rms_deg=np.sqrt(np.mean(v('angle_deg')**2)),
                        width_rms_ms=np.sqrt(np.mean(v('width_ms')**2))))
    save(HERE/'spread.csv',rows)

def scenarios():
    with (HERE/'bipolar.csv').open() as f:
        data={r['case']:r for r in csv.DictReader(f)}
    out=[]
    for n in (500,1000,2000,4000):
        cs,cf=caps(n)
        for s in (200,1e6/n):
            rec=data[('828_200000' if n==1000 else f'board_{n}') if s==200 else f'clock_{n}']
            a,b=n*scale*1e-16/cf
            gain=dict(gq=1+float(rec['rate_gain_ppm'])*1e-6,gy=1+float(rec['angle_gain_ppm'])*1e-6,
                      cross=float(rec['angle_cross_cycles']))
            for mode,kw in [('nominal',{}),('fitted_gain',gain),
                            ('gain_plus_rate_bias',dict(**gain,bq=float(rec['rate_bias']))),
                            ('plus_0.1fC',dict(bq=a,by=b)),('minus_0.1fC',dict(bq=-a,by=-b)),
                            ('plus_1fF',dict(gq=1+1e-15/cs[0],gy=1+1e-15/cs[1])),
                            ('10ns_late_read',dict(latency=1e-8*n*s))]:
                out.append(dict(case=mode,S=s,clock_Hz=n*s,bench_s=100/s,**assess(n,ramp=True,**kw)))
    save(HERE/'corners.csv',out)

if __name__=='__main__':
    scenarios()
    spread()
