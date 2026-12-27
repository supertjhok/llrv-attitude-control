"""Matched spectrum and phase-stratified pitch comparisons."""
from scipy.integrate import trapezoid
from results import *
def band(d):
    f=d['hz']
    step=(len(f)-1)//5
    return 1e6*np.sqrt(trapezoid(d['psd'].sum(0)[:step+1],f[:step+1]))
def compare():
    results=[]
    for k in ('retime','shortR','mixR'):
        z=spectrum(k)
        a={i:(v[::4] if i=='hz' else v[:,::4]) for i,v in z.items() if i in ('hz','psd')}
        results.append(dict(name=k,grid=5120,per_dec=16,LF_uV=band(z)))
        results.append(dict(name=k,grid=5120,per_dec=4,LF_uV=band(a)))
        if k!='retime':results.append(dict(name=k,grid=10240,per_dec=4,LF_uV=band(spectrum(k,10240,4))))
    save('convergence.csv',results)
    data=rows('draws.csv')
    rng=np.random.default_rng(418)
    ix=(rng.integers(4,size=(10000,4,8))*8+np.arange(8)).reshape(-1,32)
    a=[]
    for k in designs:
        for field in ('rms_us','angle_deg','width_us'):
            def vals(name):
                seq=[r for r in data if r['case']==name and r['mode']=='measured']
                assert [int(r['draw']) for r in seq]==list(range(32))
                return np.array([float(r[field])**2 for r in seq])
            x,y=vals('ref'),vals(k)
            low,high=np.percentile(100*(1-np.sqrt(y[ix].mean(1)/x[ix].mean(1))),[2.5,97.5])
            a.append(dict(name=k,field=field,reduction_pct=100*(1-np.sqrt(y.mean()/x.mean())),lower=low,upper=high))
    save('paired.csv',a)
if __name__=='__main__':compare()
