"""Sampled BDF2 adjoint with one-period Krylov projection and direct closure test."""
import numpy as np
from scipy.sparse import csc_matrix
from scipy.sparse.linalg import splu
from design4 import F
from fold import fold

def sampled(d,freq,phase=.9,limit=24):
    g,c,ix,nodes=[d[k] for k in ('g','c','ix','nodes')]
    n,p=len(nodes),g.shape[1]
    read=round(p*phase)
    assert abs(read-p*phase)<1e-7
    active=np.unique(ix[0,np.any(c!=0,axis=1)])
    r=len(active)
    u=np.zeros(n)
    u[list(nodes).index('op')]=p
    u[list(nodes).index('om')]=-p
    c=c*(F*p)
    # Reuse each phase factorization for all basis vectors.
    factors=[]
    for s in reversed(range(p)):
        h=csc_matrix((c[:,s],ix),shape=(n,n))
        h.eliminate_zeros()
        a=csc_matrix((g[:,s],ix),shape=(n,n))+1.5*h
        factors.append((s,h.T[:,active],splu(a,permc_spec='MMD_AT_PLUS_A')))
    def apply(initial,drive):
        x,y=initial[:r],initial[r:]
        hist=np.empty((p,n))
        for s,h,lu in factors:
            rhs=h@(2*x-.5*y)
            if s==read and drive:rhs+=u
            hist[s]=lu.solve(rhs,trans='T')
            y,x=x,hist[s,active]
        return np.r_[x,y],hist
    b,part=apply(np.zeros(2*r),True)
    z=np.exp(-2j*np.pi*freq/F)
    Q=np.zeros((2*r,limit))
    T=np.zeros_like(Q)
    modes=[]
    q=b/np.linalg.norm(b)
    for j in range(limit):
        Q[:,j]=q
        T[:,j],mode=apply(q,False)
        modes.append(mode)
        V=Q[:,:j+1]
        W=T[:,:j+1]
        M=V.T@W
        a=V.T@b
        coef=np.stack([np.linalg.solve(np.eye(j+1)-w*M,w*a) for w in z]).T
        bound=V@coef
        residual=z*(b[:,None]+W@coef)-bound
        err=np.max(np.max(abs(residual),axis=0)/np.max(abs(bound),axis=0))
        if err<1e-10:break
        t=W[:,-1].copy()
        for _ in range(2):t-=V@(V.T@t)
        q=t/np.linalg.norm(t)
    if not err<1e-7:raise ArithmeticError(err)
    del factors
    # Evaluate phase-dependent densities at full time resolution, one frequency at a time.
    out=[]
    actual=0.
    for i,f in enumerate(freq):
        v=part.astype(complex)
        for a,m in zip(coef[:,i],modes):v+=a*m
        actual=max(actual,np.max(abs(z[i]*v[:2,active].ravel()-bound[:,i]))/np.max(abs(bound[:,i])))
        v*=np.exp(2j*np.pi*f/F*np.arange(p)/p)[:,None]
        out.append(fold(v,d['src'],d['dst'],d['dens'],d['ef'],f))
    assert actual<1e-6
    return np.array(out).T,actual,len(modes)
