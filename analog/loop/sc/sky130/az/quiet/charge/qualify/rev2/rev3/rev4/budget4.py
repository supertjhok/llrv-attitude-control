from design4 import *
from adjoint4 import sampled
from time import perf_counter
def classify(name):
    n=name.split('.')[2][1:] if name.startswith('onoise.m.') else name
    if n.startswith(('drv','onoise_rrd','onoise_r.xcapbypass')):return 'DAC'
    if n.startswith(('firstpc','pospc','prepc','negpc','clear','flush','onoise_rclkppc','onoise_rclknpc')):return 'precharge'
    if n.startswith(('first','pos','pre','neg','onoise_rclk')):return 'drivers'
    if n.startswith(('sel','pol','park','onoise_r.xcapseg')):return 'bank'
    if n.startswith(('load','keep','la','lb','we')):return 'registers'
    return 'core'
def run(case,p,verify=False):
    path=dump(case,p)
    with np.load(path/'orbit.npz') as d:orbit=dict(d)
    with np.load(path/'native.npz') as d:pss=float(d['res'])
    f=np.geomspace(1.96,196000,41)
    start=perf_counter()
    y,err,rank=sampled(orbit,f)
    print('fold',case,p,'s',perf_counter()-start,'rank',rank,'residual',err,flush=True)
    if verify:
        idx=[0,8,24,40]
        ref,_=solve(orbit,f[idx])
        delta=np.max(np.sum(abs(y[:,idx]-ref),axis=0)/ref.sum(axis=0))
        print('full-map check',delta,flush=True)
        assert delta<1e-5
    names=orbit['names']
    summarize(case,p,names,f,y,err,rank,pss,path)

def summarize(case,p,names,f,y,err,rank,pss,path):
    groups=np.array([classify(n) for n in names])
    np.savez_compressed(D/f'{case}{p}.npz',hz=f,names=names,group=groups,psd=y)
    rows=[]
    labels=['total','core','calibration','DAC','bank','registers','precharge','drivers','added']
    for key in labels:
        mask=dict(total=groups!='',calibration=np.isin(groups,['DAC','bank','registers']),added=groups!='core').get(key,groups==key)
        psd=y[mask].sum(axis=0)
        def rms(idx):return 1e6*np.sqrt(simpson(psd[idx]*f[idx],x=np.log(f[idx])))
        rows.append(dict(case=case,phases=p,source=key,generators=mask.sum(),low_uV=rms(slice(0,9)),
            upper_uV=rms(slice(8,None)),full_uV=rms(slice(None)),closure=err,rank=rank,pss=pss,orbit=path.name))
    write(f'{case}{p}.csv',rows)
    print(rows[0],rows[2],flush=True)
if __name__=='__main__':run(sys.argv[1],int(sys.argv[2]),len(sys.argv)>3)
