import re
from periodic import periodic,execute
from bench import *
def sweep(job):
    s,mode,m,pts,steps=job
    tag=f'{mode}_{s}_{m}_{pts}_{steps}'
    kw=design(s) if mode=='trim' else dict(old=True,speed=s)
    if mode=='tuned':
        from tune import selected
        kw=selected(s)
        kw.pop('seedcm')
    ph=(.25,.50,.9) if steps==1 and mode!='tuned' else (.9,)
    l=periodic(m=m,pts=pts,steps=steps,phases=ph,**kw)
    folder=execute(tag,l,timeout=1200)
    msg=(folder/'report.log').read_text()
    ok=['PSS periodic operating point retained',f'folding {2*m+1} sidebands','cyclostationary','Periodic KLU:','PSS: convergence reached']
    if any(token not in msg for token in ok) or 'aborted' in msg or not (folder/'trace.dat').exists():
        print('FAIL',tag,msg[-420:],flush=True)
        return []
    residual=float(re.search('normalized residual ([0-9.eE+-]+)',msg)[1])
    a=np.loadtxt(folder/'trace.dat',skiprows=1,ndmin=2)
    assert a.shape[1]==1+2*len(ph) and np.isfinite(a).all() and (a[:,1::2]>0).all() and residual<=1
    print(tag,a[-1,-1]*1e6,a[0,-2],flush=True)
    rows=[]
    for j,phase in enumerate(ph):
        for f,psd,v in a[:,[0,1+j*2,2+j*2]]:
            rows.append(dict(mode=mode,S=s,M=m,points=pts,per_dec=steps,residual=residual,phase=phase,Hz=f,V2_Hz=psd,cumulative_uV=v*1e6))
    return rows
def batch(jobs,out,workers=4):
    with ThreadPoolExecutor(workers) as p:
        groups=list(p.map(sweep,jobs))
    if any(groups):save(out,[row for g in groups for row in g])
    assert all(groups)
if __name__=='__main__':
    batch([(s,mode,m,n,1) for s in (200,500) for mode in ('trim','old') for m,n in [(8,1024),(16,1024),(26,1024),(26,2048)]],'spot.csv')
