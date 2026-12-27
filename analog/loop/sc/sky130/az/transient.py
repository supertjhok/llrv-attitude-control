"""Sampled device-noise time domain check with an explicit bandwidth."""
from bench import *
def noise(job):
    s,mode,bw,seed,n=job
    opts=design(s) if mode=='trim' else dict(old=True,speed=s)
    if mode=='tuned':
        from tune import selected
        opts=selected(s)
        opts.pop('seedcm')
    a,_=build(seedcm=True,**opts)
    p,m=('diffp','diffm') if mode=='old' else ('op','om')
    f=2000*s
    step=1/(bw*6)
    cmd=f'tran {step:.13g} {(n+8)/f:.13g} 0 {step:.13g} noisefmin={f/n} noisefmax={bw} noiseseed={seed} noiselinear=1'
    try:
        z=run(a+control(cmd,[f'v({p})',f'v({m})']),'tn')
    except Exception as e:
        print(job,str(e)[-320:],flush=True)
        return []
    t=z['time']*f
    assert abs(t[-1]-n-8)<1e-4
    d=1e6*np.interp(np.arange(n)+8.90,t,z[f'v({p})']-z[f'v({m})'])
    print(job,len(t),np.std(d,ddof=1),np.std(np.diff(d),ddof=1),flush=True)
    return [dict(S=s,mode=mode,bandwidth=bw,seed=seed,index=i,uV=x) for i,x in enumerate(d)]
if __name__=='__main__':
    with ThreadPoolExecutor(3) as p:
        groups=list(p.map(noise,[(s,mode,26*s*2000,367,32) for s in [500,200] for mode in ['trim','old']]))
        if any(groups):save('transient.csv',[r for g in groups for r in g])
        assert all(groups)
