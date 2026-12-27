from study400 import *
def settled(t,x,i,start,end,target,eps):
    ph=t-i
    mask=(ph>start)&(ph<end)
    a=np.r_[start,ph[mask],end]
    v=np.interp(a,ph,x)
    bad=np.flatnonzero(abs(v-target)>eps)
    if not len(bad):return 0.
    j=bad[-1]
    if j==len(v)-1:return np.nan
    threshold=target+np.sign(v[j]-target)*eps
    return (a[j]-start+(a[j+1]-a[j])*(threshold-v[j])/(v[j+1]-v[j]))*1e9/F
def bench(job):
    name,cfg,kind,v,n,fine=job
    try:
        t,x,cm,z=transient(cfg,n,refine=fine,**{kind:v})
        q=np.arange(n)+.90
        y=np.interp(q,t,x)
        sl=slice(n//2-1,None)
        hold=kind=='pre'
        result=np.diff(y)[sl]
        i=n-1
        recover=settled(t,x,i,.43-cfg.early,.499,y[-2],1e-4) if hold else None
        packet=settled(t,x,i,.56,.9,y[-1],.000005) if not hold else None
        pre_err=(np.interp(i+.499,t,x)-y[-2])*1e6
        r=dict(name=name,kind=kind,value=v,n=n,fine=int(fine),cm=np.interp(q[-1],t,cm),last=y[-1],
               drift_ppm=1e6*np.mean(result/y[sl][:-1]) if hold else None,
               gain_bias=2000*result.mean() if not hold else None,restore_ns=recover,packet_ns=packet,
               pre_error_ppm_FS=pre_err)
        print(name,kind,v,r['drift_ppm'],r['gain_bias'],recover,packet,flush=True)
        return r
    except Exception as e:print(name,kind,v,'FAIL',str(e)[-240:],flush=True)
def batch(jobs,file):
    with ThreadPoolExecutor(5) as pool:
        rows=[r for r in pool.map(bench,jobs) if r]
    save(file,rows)
    assert len(rows)==len(jobs)
if __name__=='__main__':
    batch([(k,v,a,b,16,False) for k,v in cases.items() for a,b in [('pre',.2),('pre',1),('level',1)]],'quick.csv')
