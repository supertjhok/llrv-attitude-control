from scipy.integrate import trapezoid
from hardware import *
from time import perf_counter
from itertools import product

def crossing(t,x,edge,up,level):
    j=np.flatnonzero((abs(t[:-1]-edge)<.025)&((x[:-1]<level)&(x[1:]>=level) if up else (x[:-1]>level)&(x[1:]<=level)))
    if not len(j):raise ValueError('clock crossing missing')
    i=j[0]
    return (t[i]+(level-x[i])*(t[i+1]-t[i])/(x[i+1]-x[i])-edge)*1e9/F

def metrics(z,v,amp=1):
    t=z[:,0]*F
    if t[-1]<32:raise ValueError('truncated waveform')
    x=(z[:,1]-z[:,2])/.36
    y=np.interp(np.arange(32)+.9,t,x)
    pos=np.diff(y[4:8]).mean()
    neg=np.diff(y[9:13]).mean()
    plus=np.diff(y[19:24]).mean()
    minus=np.diff(y[27:32]).mean()
    d=(y[19:23].mean()-y[27:31].mean())/2
    slope=.5*(plus-minus)/d
    offset=plus-slope*y[19:23].mean()
    s=t>=0
    def power(k):return v*1e6*trapezoid(z[s,k],t[s])/np.ptp(t[s])
    def edge(i,phase,up=True,th=.5):return crossing(t,z[:,i],30+phase,up,th*v)
    a=edge(13,.32)
    b=edge(14,.32,False)
    return dict(gain_ppm=((pos-neg)*1000/amp-1)*1e6,zero_uV=(pos+neg)*.18e6,drift_ppm=slope*1e6,
           hold_uV=offset*.36e6,span=d,pre_ppm=max(abs(np.interp(i+.499,t,x)-y[i-1]) for i in (23,31))*1e6,
           restore_ns=np.max([settled(t,x,i,.32,.499,y[i-1],1e-4) for i in (23,31)]),
           packet_ns=np.max([settled(t,x,i,.56,.9,y[i],5e-6) for i in (7,12)]),
           power_uW=-power(6),clock_uW=power(8),dac_uW=power(9),reg_uW=power(10),
           back_mV=1e3*np.interp(30.93,t,z[:,11]-z[:,12]),
           track_ns=a,skew_ns=b-a,rise_ns=edge(13,.32,True,.9)-edge(13,.32,True,.1),
           track_gap_ns=55+a-edge(15,.298,False),az_gap_ns=30+edge(15,.298,False)-edge(18,.286,False),
           packet_gap_ns=100+edge(17,.54)-edge(16,.5,False))

def run(job):
    point,seed,code=job.get('point',tt),job.get('seed',1),job.get('code',Code())
    c,v,t,par=point
    start=perf_counter()
    row=dict(corner=c,V=v,C=t,par=par,seed=seed,bank=code.bank,dac=code.dac,steps=job.get('steps',500),
             blocks=job.get('blocks','cbd'),wire=job.get('wire',35),mode=job.get('mode','sparse'),status='ok')
    try:
        z=simulate(**job)
        row.update(metrics(z,v,job.get('amp',1)))
    except Exception as e:
        row.update(status=str(e)[-205:].replace('\n',' '))
        print('FAIL',row,flush=True)
    row['seconds']=perf_counter()-start
    return row

def batch(name,jobs,threads=11):
    with ThreadPoolExecutor(threads) as pool:
        results=list(pool.map(run,jobs))
    save(name,results)
    print(name,len(results),'failed',sum(r['status']!='ok' for r in results),flush=True)
    return results

if __name__=='__main__':
    batch('ablation.csv',[dict(blocks=b,linear=True) for b in ('c','cb')])
