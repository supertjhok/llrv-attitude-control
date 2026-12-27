"""Event-based approximation. Only bench.py runs the transistor-independent TI decks."""
import ctypes as ct
import shutil, os, subprocess
from functools import lru_cache
from concurrent.futures import ThreadPoolExecutor
from circuit import HERE,RUN,Path,np,raw,save,DEG,rms,Circuit,compile_kernel,circuit
from sweep import pulses,match

@lru_cache(None)
def kernel():
    RUN.mkdir(exist_ok=True)
    win=os.name=='nt'
    dll=RUN/('sc.dll' if win else 'sc.so')
    src=HERE/'solver.cpp'
    if not dll.exists() or dll.stat().st_mtime<src.stat().st_mtime:
        c=os.environ.get('CXX') or shutil.which('g++') or 'C:/msys64/mingw64/bin/g++.exe'
        env=dict(os.environ)
        env['PATH']=str(Path(c).parent)+os.pathsep+env['PATH']
        subprocess.run([c,'-std=c++17','-O3','-shared','-static' if win else '-fPIC',
                        str(src),'-o',str(dll)],check=True,env=env)
    f=ct.CDLL(str(dll)).sc_loop
    f.argtypes=[ct.c_int]*3+[np.ctypeslib.ndpointer(np.float64,flags='C_CONTIGUOUS')]*3
    f.restype=ct.c_int
    return f

def solve(n,seed=0,lead=.3,gq=1,gy=1,bq=0,by=0,nq=0,ny=0,rq=0,ry=0,
          cross=0,latency=0,phase=0,iq=0,iy=0,shift=0,ramp=False,pump=None,memory=None,samples=None):
    assert n>=100 and n%10==0 and -.3<latency<.2 and -.5<phase<.3+latency and 0<=shift<1
    extra=[]
    if pump is not None:
        start,release,origin,slope,linear,cubic=pump
        assert .7<=start<release<1.15 and .65<start+latency<release+latency<1.15 and .5+phase<release+latency
        extra=[release-start,origin,slope,linear,cubic,start]
    mode=2 if extra else int(bool(ramp))
    if memory is not None:
        if (pump is None and not ramp) or np.shape(memory)!=(6,):
            raise ValueError('Memory fit needs six coefficients and the ramp or pump readout')
        mode=3 if pump is None else 4
        extra.extend(memory)
    par=np.array([lead,gq,gy,bq,by,nq,ny,rq,ry,cross,latency,phase,iq,iy,shift,
                  mode,*extra],float)
    if samples is not None:
        if mode!=3 or latency!=0 or np.shape(samples)!=(102*n,2) or not np.isfinite(samples).all():
            raise ValueError('Supply finite (102*N,2) samples with ramp, memory and zero latency')
        par[15]=5
        par=np.concatenate((par,np.ravel(samples)))
    states=np.empty((102*n,6 if pump is not None else 4))
    edges=np.empty((5100,2))
    count=kernel()(n,seed,len(edges),par,edges,states)
    if count<0:raise RuntimeError(count)
    edges[:count,0]-=shift/n
    if pump is not None:
        data=states.ravel()
        states=np.column_stack((data[:408*n].reshape(-1,4),data[408*n:].reshape(-1,2)))
    return edges[:count],states

@lru_cache(None)
def reference():
    r=Circuit(compile_kernel(),seconds=102,hz=128000).run(stride=4)
    p=pulses(r.events)
    p=p[p[:,0]<100]
    assert len(p)==230
    return p,r.trajectory[:,:2]

@lru_cache(None)
def target(points):
    _,r=reference()
    t=(np.arange(points)+.5)*(100/points)
    i=(t*32000).astype(int)
    return t,r[i]+(t*32000-i)[:,None]*(r[i+1]-r[i])

def assess(n,points=100003,**kw):
    ref,_=reference()
    e,x=solve(n,**kw)
    p=pulses(e)
    ix,extra=match(ref,p)
    hit=ix>=0
    dt=1000*(p[ix[hit],0]-ref[hit,0])
    complete=hit & (ref[:,2]<100)
    dw=1000*((p[ix[complete],2]-p[ix[complete],0])-(ref[complete,2]-ref[complete,0]))
    pump=kw.get('pump')
    kind='pump' if pump is not None else ('ramp' if kw.get('ramp') else kw.get('lead',.3))
    d=dict(N=n,lead=kind,shift=kw.get('shift',0),
           late_period_ms=1000*np.mean(np.diff(p[ix[-21:],0])) if hit[-21:].all() else np.nan,
           openings=sum(p[:,0]<100),miss=sum(~hit),extra=extra,
           open_ms=rms(dt),width_ms=rms(dw),last_ms=dt[-1] if hit[-1] else np.nan,
           max_ms=max(abs(dt)))
    if points:
        t,r=target(points)
        z=t*n+d['shift']-kw.get('latency',0)
        if kw.get('samples') is not None:z=z-.1
        y=np.where(z>=.3,x[(z-.3).astype(int),0],0.)
        q=np.where(z>=.8,x[(z-.8).astype(int),1],0.)
        if pump is not None:
            start,release=pump[:2]
            def sample(pos,col):
                j=np.floor(pos).astype(int)
                f=pos-j
                v=np.where(f<release-start,x[j,col+4],x[j,col]+(f-release+start)*x[j,col+2]/n)
                return np.where(j>=0,v,0.)
            y,q=sample(z-start+.5,0),sample(z-start,1)
        elif kw.get('ramp'):
            y+=np.where(z>=.3,x[(z-.3).astype(int),2]*((z-.3)%1)/n,0.)
            q+=np.where(z>=.8,x[(z-.8).astype(int),3]*((z-.8)%1)/n,0.)
        d.update(angle_deg=DEG*rms(y-r[:,0]),rate_deg_s=DEG*rms(q-r[:,1]))
    return d

def validate():
    rows=[]
    keys=['ideal_lead','189_hold','189_lead','828_hold','828_lead','828_fine',
          'ideal_ramp','828_ramp','828_rampfine']
    for k in keys+['ramp_1000_200','ramp_2000_200','ramp_2000_500']:
        speed=k.startswith('ramp_')
        n,s=map(int,k.split('_')[1:]) if speed else (1000,200)
        a=raw(RUN/((k if speed else 'loop_'+k)+'.raw'))
        v=a['switched']
        i=np.flatnonzero(np.diff(np.rint(v)))
        t=a['time']*s+.99
        stop=5.01 if k=='ramp_1000_200' else 2.01
        assert abs(t[-1]-stop)<1e-7
        edges=t[i]+(t[i+1]-t[i])*(.5*(np.rint(v[i])+np.rint(v[i+1]))-v[i])/(v[i+1]-v[i])
        obs=solve(n,lead=0 if 'hold' in k else .3,ramp='ramp' in k)[0]
        approx=obs[obs[:,0]<stop]
        assert np.array_equal(approx[:,1],np.rint(v[i+1]))
        for j,(te,ta) in enumerate(zip(edges,approx[:,0])):
            rows.append(dict(deck=k,N=n,S=s,edge=j+1,spice_s=f'{te:.12f}',reduced_s=f'{ta:.12f}',difference_us=(te-ta)*1e6))
    save(HERE/'check.csv',rows)

def individual():
    ref,_=reference()
    rows=[]
    for n in (1000,2000):
        for name,kw in [('hold',dict(lead=0)),('lead',{}),('ramp',dict(ramp=True)),
                        ('ramp_10ns_200x',dict(ramp=True,latency=10e-9*n*200)),
                        ('ramp_10ns_500x',dict(ramp=True,latency=10e-9*n*500))]:
            p=pulses(solve(n,**kw)[0])
            ix,extra=match(ref,p)
            assert np.all(ix>=0) and not extra
            for j,((t,sign,stop),(a,_,b)) in enumerate(zip(ref,p[ix]),1):
                rows.append(dict(N=n,case=name,number=j,sign=int(sign),
                                 reference_s=f'{t:.12f}',opening_s=f'{a:.12f}',closing_s=f'{b:.12f}',
                                 delta_us=1e6*(a-t),width_error_us=1e6*((b-a)-(stop-t)) if stop<100 else np.nan))
    save(HERE/'firings.csv',rows)

def decks():
    for s in (200,500):
        (HERE/f'ramp_2000_{s}.cir').write_text(circuit(amp='828',N=2000,S=s,local=True,offset=.99,
            stop=1.02,read='ramp',compact=True,rel='3e-5'),encoding='ascii')

if __name__=='__main__':
    decks()
    individual()
    if '--tables' not in __import__('sys').argv:
        validate()
    rows=[]
    for n in (100,200,250,400,500,800,1000,1250,1600,2000,2500,4000,5000,8000,10000,16000):
        for lead in (0,.3,'ramp'):
            for shift in np.arange(8)/8:
                rows.append(assess(n,lead=0 if lead=='ramp' else lead,ramp=lead=='ramp',shift=shift))
    save(HERE/'timing.csv',rows)
    for amp in ('ideal','828'):
        (HERE/f'pitch_{amp}.cir').write_text(circuit(amp=amp,local=True,offset=.99,stop=1.02,
            compact=True,rel='3e-5'),encoding='ascii')
    (HERE/'ramp_828.cir').write_text(circuit(amp='828',local=True,offset=.99,
        stop=1.02,read='ramp',compact=True,rel='3e-5'),encoding='ascii')
    (HERE/'step_828.cir').write_text(circuit(amp='828',test='step',cycles=32,local=True),encoding='ascii')
