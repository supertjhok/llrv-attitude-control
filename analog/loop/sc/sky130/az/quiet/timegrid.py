"""Periodic adjoint of the charge-form differential-algebraic equations."""
from scipy.integrate import trapezoid
from fold import *
from scipy.sparse import csc_matrix
from scipy.sparse.linalg import splu

def solve(orbit,freq,phase=.90,order=2,observe=None):
    g,c,ix,nodes=[orbit[k] for k in ('g','c','ix','nodes')]
    n,p=len(nodes),g.shape[1]
    u=np.zeros(n)
    u[list(nodes).index('op')]=p
    u[list(nodes).index('om')]=-p
    read=round(p*phase)
    assert abs(read-p*phase)<1e-7 and order in (1,2)
    # Only equations with a differentiated charge can couple to another phase.
    active=np.unique(ix[0,np.any(c!=0,axis=1)])
    r=len(active)
    b=order*r
    c=c*(F*p)
    lhs=g+(1.5 if order==2 else 1.)*c
    def backward(initial,output=False):
        x,y=initial[:r],initial[r:]
        if output:history=np.zeros((len(freq),p,n),complex)
        for s in reversed(range(p)):
            a=csc_matrix((lhs[:,s],ix),shape=(n,n))
            h=csc_matrix((c[:,s],ix),shape=(n,n))
            h.eliminate_zeros()
            rhs=h.T[:,active]@(2*x-.5*y if order==2 else x)
            if s==read:
                if output:rhs[:,:len(freq)]+=u[:,None]
                else:rhs[:,-1]+=u
            sol=splu(a,permc_spec='COLAMD').solve(rhs,trans='T')
            if output:history[:,s,:]=sol[:,:len(freq)].T+1j*sol[:,len(freq):].T
            y,x=x,sol[active]
        return np.vstack((x,y)) if not output else history
    # Last column is the particular solution, others form the one-cycle map.
    transform=backward(np.eye(b,b+1))[:b]
    z=np.exp(-2j*np.pi*freq/F)
    future=np.stack([np.linalg.solve(np.eye(b)-w*transform[:,:b],w*transform[:,b]) for w in z],axis=1)
    vec=backward(np.hstack((future.real,future.imag)),True)
    closed=vec[:,:order,active].reshape(len(freq),-1)
    err=np.max(abs(z[:,None]*closed-future.T))/np.max(abs(future))
    if not np.isfinite(err) or err>1e-5:raise ArithmeticError(err)
    values=[]
    for f,v in zip(freq,vec):
        v*=np.exp(2j*np.pi*f/F*np.arange(p)/p)[:,None]
        if observe is not None:observe(f,v)
        values.append(fold(v,orbit['src'],orbit['dst'],orbit['dens'],orbit['ef'],f))
    return np.array(values).T,err

def grid(tag,order=2,steps=4):
    path=ROOT/'runs'/tag
    with np.load(path/'orbit.npz') as d:orbit=dict(d)
    freq=np.geomspace(19.6,196000,4*steps+1)
    psd,err=solve(orbit,freq,order=order)
    np.savez_compressed(path/f'bdf{order}_{steps}',hz=freq,names=orbit['names'],psd=psd,res=err)
    print(tag,order,steps,err,np.sqrt(trapezoid(psd.sum(axis=0),freq))*1e6,flush=True)
if __name__=='__main__':
    grid('dump')
