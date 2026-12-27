from scipy.integrate import trapezoid
from screen import *
def test(job):
    tag,cfg,kind,v,n=job
    kw={kind:v}
    a=lines(cfg,cycles=n,**kw)
    z=run(a,'quiet')
    t=z['time']*F
    phase=np.arange(n)+.90
    assert t[-1]>n
    y=np.interp(phase,t,(z['v(op)']-z['v(om)'])/.36)
    cm=np.interp(phase,t,(z['v(op)']+z['v(om)'])/2)
    region=t>=3
    delta=np.diff(y)[n//2-1:]
    row=dict(case=tag,comp=cfg.get('comp',2.83),kind=kind,value=v,cycles=n,cm=cm[-1],
        uW=-1.8e6*trapezoid(z['i(Vsup)'][region],t[region])/np.ptp(t[region]),last=y[-1],
        result=np.mean(delta/y[n//2-1:-1])*1e6 if kind=='pre' else delta.mean()*2000)
    print(tag,kind,v,round(cm[-1],6),round(row['result'],8),round(y[-1],7),flush=True)
    return row
def batch(jobs,file,workers=5):
    def safe(job):
        try:return test(job)
        except Exception as e:print(job,'FAIL',str(e)[-250:],flush=True)
    with ThreadPoolExecutor(workers) as pool:
        rows=[r for r in pool.map(safe,jobs) if r]
    if rows:write(file,rows)
    return rows
