"""Compare nominal cells on matched grids using the diagnostic build."""
from refine import *
from lab import sim
from timegrid import solve
from budget import group
from scipy.integrate import simpson
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
from lab import ROOT as QUIET

def noise(job):
    name,d,p=job
    a=d.apply(convert(replace(cfg,early=d.early).deck(p=p)))
    tag='rev2_'+sha256(('\n'.join(a)).encode()).hexdigest()[:16]
    path=QUIET/'runs'/tag
    if not (path/'orbit.npz').exists():sim(tag,a,dump=True)
    with np.load(path/'orbit.npz') as z:orbit=dict(z)
    with np.load(path/'native.npz') as z:pss=float(z['res'])
    f=np.geomspace(1.96,196000,41)
    psd,err=solve(orbit,f)
    labels=np.array([group(s) for s in orbit['names']])
    rows=[]
    for key in ['total']+sorted(set(labels)):
        y=psd.sum(axis=0) if key=='total' else psd[labels==key].sum(axis=0)
        def rms(idx):return 1e6*np.sqrt(simpson(y[idx]*f[idx],x=np.log(f[idx])))
        rows.append(dict(name=name,phases=p,source=key,low_uV=rms(slice(0,9)),upper_uV=rms(slice(8,None)),full_uV=rms(slice(None)),closure=err,pss=pss))
    print(rows[0],flush=True)
    return rows

def compare(file,jobs):
    with ProcessPoolExecutor(4) as pool:
        results=[pool.submit(noise,j) for j in jobs]
        rows=[]
        for job,future in zip(jobs,results):
            try:rows+=future.result()
            except Exception as e:print(job,'failed',repr(e),flush=True)
        if rows:save(file,rows)
    assert sum(r['source']=='total' for r in rows)==len(jobs)
if __name__=='__main__':
    compare('noise_screen.csv',[(name,d,2560) for name,d in [('ref',Design()),('n',start),('wide',replace(start,wide=2)),('both',replace(start,both=True))]])
