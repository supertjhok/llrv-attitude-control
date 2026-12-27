"""Direct switch-level checks of step size, glitches and incomplete transfer."""
from circuit import run, RUN, HERE, raw, sample, np, save, circuit
from concurrent.futures import ThreadPoolExecutor
import sys

def jobs():
    for amp in ('ideal','189','828'):
        for f in [2e4,1e5,2e5,5e5,1e6,2e6,5e6,10e6]:
            yield f'{amp}_{int(f)}',dict(amp=amp,S=int(f/1000))
    for n in (250,500,1600,2000,2500,4000,5000,8000,10000,16000):
        yield 'board_'+str(n),dict(amp='828',N=n,S=200)
    for n in (250,500,1000,1600,2000,2500,4000,5000,8000,10000):
        yield 'clock_'+str(n),dict(amp='828',N=n,S=1e6/n)
    for k,args in [('stray828',dict(amp='828',cap_pf=.2)),('fine828',dict(amp='828',refine=3,rel='2e-6')),
                   ('large',dict(scale=1,ron=100)),('stray',dict(cap_pf=.2)),
                   ('fine',dict(refine=3,rel='2e-6')),('base',dict(read='raw')),
                   ('half',dict(N=2000,S=100)),('double',dict(N=500,S=400))]:
        yield k,args

def measure(name,kw):
    p=RUN/(name+'.raw')
    s,n=kw.get('S',200),kw.get('N',1000)
    m=32
    q,y=sample(p,s,n,m)
    a=raw(p)
    t=a['time']*(s*n)
    x=np.arange(9,m+1)
    # Increment per cycle and gain of the second SC integrator against actual q.
    dq=np.diff(q)[8:]*n
    dy=np.diff(y)[8:]*n/q[9:]
    # Peak excursion away from the previous held rate during a transfer.
    w=(t>=9.5)&(t<31.5)
    i=np.floor(t[w]-.5).astype(int)
    err=a['q'][w]-q[i-1]
    held=a['rate'][w]-q[i-1]
    # Glitch remaining at the start of the read window relative to late plateau.
    pre=np.interp(x-.20,t,a['q'])-q[x-1]
    return dict(case=name,amp=kw.get('amp','189'),S=s,N=n,clock_Hz=s*n,
                q_step=float(dq.mean()/n),q_ppm=(dq.mean()-1)*1e6,angle_ppm=(dy.mean()-1)*1e6,
                q_start_ppm=q[0]*n*1e6-1e6,
                q_excursion_steps=max(abs(err))*n,read_excursion_steps=max(abs(held))*n,
                residual_steps=max(abs(pre))*n,
                worst_rate_V=max(abs(a['q'])),last_rate=q[-1],last_angle=y[-1])

def check(job):
    k,kw=job
    run(k,cycles=32,test='step',**kw)
    return measure(k,kw)

def bipolar(job):
    k,kw=job
    m=32
    s,n=kw.get('S',200),kw.get('N',1000)
    positive=sample(RUN/(k+'.raw'),s,n,m)
    negative=sample(run(k+'_minus',cycles=m,test='negative',**kw),s,n,m)
    q,y=(np.array(positive)-np.array(negative))/2
    dq,dy=(np.diff(z)[8:]*n for z in (q,y))
    # Fit the angle increment to the settled q. A constant term captures
    # the effect of residual settling proportional to the rate increment.
    slope,intercept=np.polyfit(q[9:],dy,1)
    bias=np.diff((np.array(positive)+np.array(negative))/2,axis=1)[:,8:]*n
    return dict(case=k,**{name:v for name,v in measure(k,kw).items() if name not in ('case','q_ppm','angle_ppm')},
                rate_gain_ppm=(dq.mean()-1)*1e6,angle_gain_ppm=(slope-1)*1e6,
                angle_cross_cycles=intercept*n,rate_bias=bias[0].mean(),angle_bias=bias[1].mean(),
                nonlinear_residual=max(abs(dy-slope*q[9:]-intercept)))

def pilot(args):
    amp,read=args
    return run('loop_'+amp+'_'+read,amp=amp,read=read,compact=True,offset=.99,
               stop=1.02,rel='3e-5')

if __name__=='__main__':
    with ThreadPoolExecutor(max_workers=3) as pool:
        if 'bipolar' in sys.argv:
            save(HERE/'bipolar.csv',list(pool.map(bipolar,jobs())))
        elif 'loop' in sys.argv:
            print(list(pool.map(pilot,[(a,r) for a in ('189','828') for r in ('lead','hold')]+[('ideal','lead')])))
            for a in ('ideal','828'):
                pilot((a,'ramp'))
            for mode,suffix in [('lead','fine'),('ramp','rampfine')]:
                run('loop_828_'+suffix,amp='828',read=mode,compact=True,offset=.99,
                    stop=1.02,rel='5e-6',refine=2)
        elif 'speed' in sys.argv:
            jobs2=[pool.submit(run,f'ramp_{n}_{s}',amp='828',read='ramp',N=n,S=s,compact=True,
                        offset=.99,stop=1.02 if n==2000 else 4.02,rel='3e-5')
                   for n,s in [(2000,200),(2000,500),(1000,200)]]
            for j in jobs2: print(j.result())
        elif 'summarize' in sys.argv:
            save(HERE/'bench.csv',[measure(k,w) for k,w in jobs()])
        else:
            rows=list(pool.map(check,jobs()))
            save(HERE/'bench.csv',rows)
