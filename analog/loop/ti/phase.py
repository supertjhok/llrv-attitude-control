"""Loaded AC transfer and phase error against an ideal pair of integrators."""
from macro import *


def read_ac(path):
    header,data=path.read_bytes().split('Binary:\n'.encode('utf-16le'),1)
    h=header.decode('utf-16le')
    assert 'AC Analysis' in h and 'complex' in h
    names=[line.split()[1].lower().removeprefix('v(').removesuffix(')')
           for line in h.split('Variables:\n')[1].splitlines()]
    x=np.frombuffer(data,'<c16').reshape(-1,len(names))
    assert len(x)==int(re.search('No. Points: +([0-9]+)',h)[1]) and np.isfinite(x).all()
    return dict(zip(names,x.T))


def phase(path,s):
    z=read_ac(path)
    f=z['frequency'].real
    inv=2j*np.pi*f/s
    h=z['rate']*inv
    t=z['attitude']*inv**2
    def delay(x):
        return -np.angle(x)/(2*np.pi*f)*1e9
    return f,h,t,delay(h),delay(t/h)


def summary(path,s,amps=None,lead='original'):
    f,h,t,q,j=phase(path,s)
    def at(v,k):
        return float(np.interp(np.log(k*s),np.log(f),v))
    parts,r10,r15,_,_,ci=values(s,amps,lead)
    # Avoid fitting leakage at low speeds. Keep the fit below 25 kHz to limit
    # sensitivity to higher poles, and above the dominant oscillation.
    fit=np.clip(5*s,1000,25000)
    v1,v2=at(q,fit/s),at(j,fit/s)
    return dict(S=s,amps='/'.join(parts),ci10_pF=ci[0],ci15_pF=ci[1],
        q_ns=at(q,1.162),angle_ns=at(q+j,1.162),fit_Hz=fit,qfit_ns=v1,extrafit_ns=v2,
        q20_ns=at(q,20),extra20_ns=at(j,20),q_ppm=(at(abs(h),1.162)-1)*1e6,
        theta_ppm=(at(abs(t),1.162)-1)*1e6,
        target10_pF=round(ci[0]+1000*v1/(2*r10),1),
        target15_pF=round(ci[1]+1000*v2/r15,1))
