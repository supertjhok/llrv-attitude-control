"""First-order gain/phase projection and nonlinear replay of TI output noise."""
from scipy.integrate import trapezoid
from var_spice import TUNED, LIMITS, WORK, HERE, table, np, re
from macro import compile_kernel, save, DEG, rms, design, values
from phase import read_ac
from loop import response, transition
from derivatives import prop
from performance import KT
from scipy.fft import irfft
from functools import lru_cache

def checked(name):
    p=WORK/('uc_'+name+'.raw')
    log=p.with_suffix('.log').read_text(errors='replace').lower()
    assert 'total elapsed time:' in log and 'warning:' not in log and 'error:' not in log,p
    return p

def ac_slopes(s):
    z=read_ac(checked(f'ac{s}ext'))
    m=len(LIMITS)
    f,q,a=[z[k].reshape(2*m+1,2) for k in ['frequency','rate','attitude']]
    f=f.real
    np.testing.assert_allclose(f,np.tile([1.162*s,20*s],(2*m+1,1)))
    assert np.max(abs(q[:,0]*2*np.pi*1.162-(-1j)))<.04
    assert np.max(abs(a[:,0]*(2*np.pi*1.162)**2+1))<.04
    out={}
    for i,(k,b) in enumerate(LIMITS.items(),1):
        zero=k[:2] in ('Cs','Cl','Cp')
        span=b if zero else 2*b
        l=m if zero else m-i
        def measure(h):
            d=np.log(h[m+i]/h[l])/span
            return d.real*1e6,-d.imag/(2*np.pi*f[m])*1e9
        g,t=measure(q)
        h,u=measure(a/q)
        out[k]=np.array([g[0],h[0],t[0],u[0],g[1],h[1],t[1],u[1]])
    return out

# q' = (1+gq)*(T - tq*T'), angle' = (1+ga)*(q - ta*q') in model time.
# Delays are signed, small relative to the 50 ms rocket time constant.
@lru_cache(None)
def dynamics(hz, gq=0.,ga=0.,tq=0.,ta=0.):
    A,U=np.zeros((9,9)),np.zeros(9)
    A[8,8],U[8]=-20.,20.
    A[2,8],U[2]=(1+gq)*(1+20*tq),-(1+gq)*20*tq
    A[6,2],A[6,8],U[6]=1+ga,-(1+ga)*ta*A[2,8],-(1+ga)*ta*U[2]
    return np.ascontiguousarray(prop(A,1/hz)),response(A,U,1/hz)

@lru_cache(None)
def kernel():
    return compile_kernel(forced=True)

def replay(hz,force=None,init=None,coeff=(0.,0.,0.,0.)):
    # Test every event against the same fixed-grid, noise-free reference.
    out=np.empty((20401,3))
    edges=np.empty((5100,2))
    if init is None:init=np.zeros(9)
    if force is None:force=np.zeros((hz*102,9))
    assert force.shape==(hz*102,9) and init.shape==(9,)
    n=kernel()(hz*102,hz,hz//200,0,len(edges),*dynamics(hz,*coeff),np.zeros((8,8)),init,
               force,np.ones(4),out,edges,np.zeros(4))
    assert n>=460 and np.isfinite(out).all()
    return out[:20001,:2]*DEG,edges[:460].copy()

def delta(test,base):
    a,x=test
    b,y=base
    assert np.array_equal(x[:,1],y[:,1])
    t=1000*(x[:,0]-y[:,0])
    assert np.max(abs(t))<100
    return np.concatenate(((a-b).T.ravel(),t[::2],t[1:458:2]-t[:458:2]))

def groups(y):
    return np.split(y,[20001,40002,40232],axis=-1)

def metrics(v):
    a,q,t,w=groups(v)
    return np.array([rms(a),rms(q),rms(t),rms(w),t[-1]])

def jacobian(hz=8000):
    center=replay(hz)
    cols=[]
    for j in range(4):
        e=np.eye(4)[j]*1e-6
        cols.append((delta(replay(hz,coeff=e),center)-delta(replay(hz,coeff=-e),center))/2)
    # per ppm or model microsecond of incremental delay
    return np.stack(cols)

def spectrum(s,key):
    path=checked(f'{key}{s}')
    head,data=path.read_bytes().split('Binary:\n'.encode('utf-16le'),1)
    h=head.decode('utf-16le')
    assert 'Noise Spectral Density' in h and 'real double' in h
    names=[r.split()[1].lower() for r in h.split('Variables:\n')[1].splitlines()]
    v=np.frombuffer(data,'<f8').reshape(-1,len(names))
    assert v.shape[0]==331 and np.isfinite(v).all() and np.min(np.diff(v[:,0]))>0
    assert names[-2]=='v(onoise)'
    # LTspice also exports diode noise subterms such as D1.fid within D1.
    cols=[j for j in range(2,len(names)-2) if '.' not in names[j] or names[j].split('.')[0]+')' not in names]
    np.testing.assert_allclose(np.linalg.norm(v[:,cols],axis=1),v[:,-2],rtol=1e-6,atol=1e-18)
    return v[:,0],v[:,-2]

def psd(s):
    f,q=spectrum(s,'rate')
    _,a=spectrum(s,'local')
    _,y=spectrum(s,'total')
    # Measure propagation from rate to angle using the loaded nominal transfer.
    z=read_ac(WORK/f'ac_{s}tuned.raw')
    h=np.interp(np.log(f),np.log(z['frequency'].real),np.log(abs(z['attitude']/z['rate'])))
    mask=(f>=.11)&(f<=1e8)
    check=np.hypot(np.exp(h)*q,a)/y-1
    return f,np.stack((q,a)),np.max(abs(check[mask]))

@lru_cache(None)
def band(s,hz,cut):
    f,asd,_=psd(s)
    n=102*hz
    # Represent frequencies below the first positive FFT bin separately.
    k=np.arange(1,102*cut+1)
    freq=s*k/102
    def amp(freq):
        return np.array([np.exp(np.interp(np.log(freq),np.log(f),np.log(v))) for v in asd])
    scale=amp(freq)*np.sqrt(s/102)*.5*n
    # A finite run also samples slow drift. Independent log bins down to 0.01 Hz.
    edges=np.geomspace(.01,.5*s/102,13) if .5*s/102>.01 else np.array([.01])
    sub=np.sqrt(edges[1:]*edges[:-1])
    t=np.linspace(0,102,1021)
    basis=2*np.pi*sub[:,None]/s*t[None,:]
    slopes=amp(sub)*np.sqrt(np.diff(edges))*2*np.pi*sub/s
    if freq[0]*.5<.01:
        scale[:,0]*=np.sqrt((1.5*freq[0]-.01)/freq[0])
    return scale,slopes,np.stack((np.cos(basis),np.sin(basis))),t

def noise_run(s,seed,hz=2000,cut=200,reset=True):
    # Output perturbations of each stage pair. Correlated angle noise from
    # the first pair is integrated by the plant. Use increments so low
    # frequencies start at reset rather than a stationary integrator output.
    assert cut<hz/2
    n=hz*102
    scale,slopes,basis,t=band(s,hz,cut)
    rng=np.random.default_rng(seed)
    init=np.zeros(9)
    _,_,_,c5,c1,_=values(s)
    if reset:
        init[[2,6]]=rng.normal(size=2)*np.sqrt(KT/np.array([c5,c1]))*[.5,np.pi/3.6]
    force=np.zeros((n,9))
    for j,col in enumerate([2,6]):
        z=np.zeros(n//2+1,complex)
        r=np.random.default_rng(seed*4+j)
        z[1:1+scale.shape[1]]=(r.normal(size=(scale.shape[1],2))@[1,1j])*scale[j]
        # Stationary initial value only for the higher bands above 8 model Hz.
        init[col]+=2*z[1+8*102:].real.sum()/n
        wave=irfft(z,n=n)
        force[:-1,col]=np.diff(wave)
        force[-1,col]=wave[0]-wave[-1]
        if slopes.shape[1]:
            slow=np.einsum('ab,abk->k',rng.normal(size=slopes.shape)*slopes[j],basis)
            force[:,col]+=np.interp((np.arange(n)+.5)/hz,t,slow)/hz
    force[:,6]+=force[:,2]*.5/hz
    return replay(hz,force,init)

def noise_stats(s,n,hz,cut):
    base=replay(hz)
    vals=np.stack([delta(noise_run(s,i+57201,hz,cut),base) for i in range(n)])
    sd=vals.std(axis=0,ddof=1)
    a,q,t,w,last=metrics(sd)
    f,d,check=psd(s)
    wide=[np.sqrt(trapezoid(y[f>=cut*s]**2,f[f>=cut*s])) for y in d]
    return dict(S=s,trials=n,hz=hz,band_model_Hz=cut,rate_oob_V=wide[0],angle_local_oob_V=wide[1],
                spectrum_check=check,angle_deg=a,rate_deg_s=q,opening_ms=t,width_ms=w,last_ms=last),sd

if __name__=='__main__':
    import sys
    n=int(sys.argv[1]) if len(sys.argv)>1 else 32
    results,curves,spectra=[],[],[]
    for s in sorted(TUNED):
        row,sd=noise_stats(s,n,2000,200)
        print(s,row['opening_ms'],row['spectrum_check'],flush=True)
        results.append(row)
        f,d,_=psd(s)
        _,y=spectrum(s,'total')
        spectra.extend(dict(S=s,Hz=h,rate_V_rtHz=q,local_angle_V_rtHz=a,total_angle_V_rtHz=b)
                       for h,q,a,b in zip(f,*d,y))
        curves.extend(dict(S=s,firing=i+1,sigma_ms=x) for i,x in enumerate(groups(sd)[2]))
    for s in sorted(TUNED):
        for hz,cut in [(4000,800)]+([(4000,200),(8000,800)] if s in [1,200,1000,5000,10000] else []):
            results.append(noise_stats(s,n,hz,cut)[0])
    save(HERE/'ti_noise.csv',results)
    save(HERE/'ti_noise_events.csv',curves)
    save(HERE/'ti_spectra.csv',spectra)
