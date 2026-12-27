"""Independent noisy transient check. Use identical bandwidths and seeds."""
from final400 import *
def noisy(job):
    name,cfg,bw,seed=job
    l=lines(cfg,cycles=40)
    dt=1/(6*bw)
    cmd=f'tran {dt:.13g} 100u 0 {dt:.13g} noisefmin=12500 noisefmax={bw} noiseseed={seed} noiselinear=1'
    # Same transient tolerances in both cells.
    l=l[:l.index('.control')]+control(cmd,['v(op)','v(om)'])
    try:
        z=run(l,'quiettn')
        t=z['time']*F
        assert abs(t[-1]-40)<1e-5
        d=1e6*np.interp(np.arange(32)+8.9,t,z['v(op)']-z['v(om)'])
        print(name,bw,seed,len(t),np.std(d,ddof=1),flush=True)
        return [dict(case=name,Hz=bw,seed=seed,index=i,uV=x) for i,x in enumerate(d)]
    except Exception as e:
        print(job,'FAIL',str(e)[-260:],flush=True)
        return []
if __name__=='__main__':
    with ThreadPoolExecutor(5) as pool:
        jobs=[(name,cfg,b*F,seed) for b in (104,256) for seed in (401,433) for name,cfg in [('original',dict(BASE,relax=True)),('quiet',FINAL)]]
        groups=list(pool.map(noisy,jobs))
    write('transient.csv',[r for group in groups for r in group])
    assert all(groups)
