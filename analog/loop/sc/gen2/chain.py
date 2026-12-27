"""Cascaded rate and angle, including readout and externally biased signals."""
from scipy.integrate import trapezoid
from bridge import raw,run,save,np,HERE,deck
from concurrent.futures import ThreadPoolExecutor
SELECTED={200:'filtered',500:'phase'}

def hardware(s):
    return dict(speed=s,track=8 if s==200 else 16,rate_trim=1.0445 if s==200 else 1.048,
                release=1.03,cancel=.5,width=1)
def cases():
    for s in (200,500):
        hw=hardware(s)
        for name,kw in [('zero',dict(value=0)),('plus',dict(value=1)),('minus',dict(value=-1)),
                        ('early',dict(release=1.01)),('late',dict(release=1.05)),
                        ('mid',dict(value=-.5,initial=(.2,1.))),('still',dict(value=0,initial=(.2,1.))),
                        ('fine',dict(fine=True)),('nomirror',dict(cancel=0,initial=(.2,1.)))]:
            yield name+str(s),dict(dict(hw,mode='chain',cycles=7,read=True),**kw)
        for name,start,release in [('short',.90,1.008),('shorter',.94,1.005),('tuned',.8,1.0285)]:
            for suffix,kw in [('',{}),('_bias',dict(initial=(.2,1.),value=-.5))]:
                yield name+suffix+str(s),dict(hw,mode='chain',cycles=7,read=True,
                    start=start,**kw) | dict(release=release)
        for pole in (10,30):
            for suffix,kw in [('',{}),('_bias',dict(initial=(.2,1.),value=-.5)),
                              ('_band',dict(initial=(.05938,.981236),value=-.8))]:
                yield f'lp{pole}{suffix}{s}',dict(hw,mode='chain',cycles=7,read=True,
                    start=.94,pole_ns=pole,**kw) | dict(release=1.005)
        for width in (4,8) if s==500 else (4,):
            for suffix,kw in [('',{}),('_bias',dict(initial=(.2,1.),value=-.5)),
                              ('_band',dict(initial=(.05938,.981236),value=-.8))]:
                yield f'w{width}{suffix}{s}',dict(hw,mode='chain',cycles=7,read=True,
                    start=.94,pole_ns=30,**kw) | dict(release=1.005,track=width)
        for name,release in [('filtered',1.008),('retimed',1.0095 if s==500 else 1.0075)]:
            for suffix,kw in [('',{}),('_bias',dict(initial=(.2,1.),value=-.5)),
                              ('_band',dict(initial=(.05938,.981236),value=-.8)),
                              ('_fine',dict(fine=True))]:
                yield name+suffix+str(s),dict(hw,mode='chain',cycles=7,read=True,
                    start=.90,pole_ns=30,**kw) | dict(release=release)
        if s==500:
            for suffix,kw in [('',{}),('_bias',dict(initial=(.2,1.),value=-.5)),
                              ('_band',dict(initial=(.05938,.981236),value=-.8)),
                              ('_fine',dict(fine=True))]:
                yield 'phase'+suffix+'500',dict(hw,mode='chain',cycles=7,read=True,
                    start=.901,pole_ns=30,**kw) | dict(release=1.0105)
def trace(name,opts):
    z=raw(run('chain_'+name,**opts))
    s,n=opts['speed'],2000
    t=z['time']*n*s
    assert abs(t[-1]-opts['cycles']-.48)<1e-5
    i=np.arange(2,opts['cycles']+1)
    q=np.interp(i-.15,t,z['q'])
    y=np.interp(i+.35,t,z['y'])
    qdot=np.diff(q)*n
    ydot=np.diff(y)*n
    # Compare with tangent through actual plateaus, including the track aperture.
    def compare(signal,k,base,derivative):
        grid=np.linspace(-.2,.8,4001)+(opts.get('start',.8)-.8)
        v=np.interp(k[:-1,None]+grid,t,z[signal])
        err=v-base[:-1,None]-derivative[:-1,None]*grid/n
        # Exclude two more periods to let a large DC state settle through
        # the hold switch. Keep the first observed peak for diagnostics.
        late=err[2:]
        return (1e6*np.mean(trapezoid(late,grid,axis=1)),1e6*np.sqrt(np.mean(late**2)),
                1e6*np.max(abs(late)),1e6*np.max(abs(err[0])))
    u=opts.get('value',1)
    aq,rq,pq,firstq=compare('rate',i,q,np.full(len(q),u))
    ay,ry,py,firsty=compare('attitude',i+.5,y,q)
    direct=compare('directy',i+.5,y,q)[2] if 'directy' in z else py
    r=dict(case=name,S=s,release=opts['release'],input=u,q0=opts.get('initial',(0,0))[0],
           y0=opts.get('initial',(0,0))[1],q_increment_err_ppm=1e6*(qdot.mean()-u),
           y_increment_err_ppm=1e6*np.mean(ydot-q[1:]),
           q_mean_uV=aq,q_rms_uV=rq,q_pk_uV=pq,y_mean_uV=ay,y_rms_uV=ry,y_pk_uV=py,
           direct_y_pk_uV=direct,first_q_pk_uV=firstq,first_y_pk_uV=firsty,
           q_cm_end_mV=z['qcm'][-1]*1e3,y_cm_end_mV=z['ycm'][-1]*1e3)
    print(name,*[round(float(r[x]),3) for x in ('q_increment_err_ppm','y_increment_err_ppm','q_mean_uV','y_mean_uV')],flush=True)
    return r

def test(job):
    return trace(*job)
if __name__=='__main__':
    with ThreadPoolExecutor(max_workers=3) as pool:
        fs=[pool.submit(test,job) for job in cases()]
        rows=[]
        for f in fs:
            try:rows.append(f.result())
            except Exception as err:print(str(err)[-300:],flush=True)
        if len(rows)!=len(fs):raise RuntimeError('incomplete chain sweep')
        save(HERE/'chain.csv',rows)
