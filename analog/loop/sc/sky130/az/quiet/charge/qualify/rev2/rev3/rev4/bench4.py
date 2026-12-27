from scipy.integrate import trapezoid
from circuit import *
from time import perf_counter
def run(job):
    start=perf_counter()
    opts=job.copy()
    label=opts.pop('label')
    point=opts.get('point',tt)
    v=point[1]
    delay=opts.get('delay',1)
    initial=opts.pop('initial',0.)
    brief=opts.get('brief',True)
    clocks=opts.pop('clocks',17 if brief else 32)
    code=opts.get('code',Code())
    row=dict(label=label,corner=point[0],V=v,C=point[2],par=point[3],seed=opts.get('seed',1),
             delay=delay,init=opts.get('init',True),initial=initial,dac=code.dac,bank=code.bank,cycles=clocks,status='ok')
    try:
        a=cell(**opts)
        for j,l in enumerate(a):
            if initial and l.startswith(('Vprep ','Vprem ')):
                sign=1 if l.startswith('Vprep ') else -1
                a[j]=l.split('PWL(')[0]+f'PWL(0 {sign*initial} 100n {sign*initial} 105n 0 '+ ' '.join(l.split('PWL(')[1].split()[2:])
            if l.startswith('tran ') and clocks<17:
                z=l.split()
                z[2]=str((clocks+delay+.02)/F)
                a[j]=' '.join(z)
        _,z=spice(a,row['seed'],timeout=1100)
        z[:,0]-=delay/F
        t=z[:,0]*F
        assert t[-1]>=clocks
        x=z[:,1]-z[:,2]
        y=np.interp(np.arange(clocks)+.9,t,x)
        row.update(first_uV=y[0]*1e6,second_uV=y[1]*1e6,cm_V=np.interp(.9,t,(z[:,1]+z[:,2])/2),
          first_ref_uV=1e6*np.interp(.93,t,z[:,11]-z[:,12]),back_uV=1e6*np.interp(clocks-.07,t,z[:,11]-z[:,12]))
        if clocks==32:row.update(metrics(z,v))
        elif clocks==17:
            amp=opts.get('amp',1)
            pos,neg=np.diff(y[1:4]).mean(),np.diff(y[4:7]).mean()
            plus,minus=np.diff(y[9:12]).mean(),np.diff(y[14:17]).mean()
            drift=(plus-minus)/(y[9:11].mean()-y[14:16].mean())
            row.update(gain_ppm=((pos-neg)/.36*1000/amp-1)*1e6,zero_uV=(pos+neg)*.5e6,
                hold_uV=(plus-drift*y[9:11].mean())*1e6,drift_ppm=drift*1e6,
                pre_ppm=max(abs(np.interp(i+.499,t,x)-y[i-1]) for i in (11,16))*1e6/.36)
        active=t>=0
        for k,key in [(6,'power'),(8,'clock'),(9,'dac'),(10,'reg')]:
            row[key+'_uW']=(-1 if k==6 else 1)*v*1e6*trapezoid(z[active,k],t[active])/np.ptp(t[active])
        row['reset_pJ']=-v*1e12*trapezoid(z[~active,6],z[~active,0]) if delay else 0
    except Exception as e:
        row.update(status=repr(e)[-300:])
    row['seconds']=perf_counter()-start
    print(label,row['status'],row.get('gain_ppm'),row.get('first_uV'),flush=True)
    return row

def batch4(name,jobs,n=6):
    from concurrent.futures import as_completed
    with ThreadPoolExecutor(n) as pool:
        futures={pool.submit(run,job):i for i,job in enumerate(jobs)}
        rows={}
        for f in as_completed(futures):
            rows[futures[f]]=f.result()
            write(name,[rows[i] for i in sorted(rows)])
if __name__=='__main__':
    batch4('macro4.csv',[dict(label='full',point=p,brief=False) for p in [tt,cold,hot,('ss',1.62,-40,'all')]]+
      [dict(label='dac_only',brief=False,delay=0),dict(label='reset_only',brief=False,low=False)])
