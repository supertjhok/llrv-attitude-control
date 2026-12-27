"""Full cross spectral matrix on a single coupled periodic orbit."""
from devices import *
from scipy.sparse import csc_matrix
from scipy.sparse.linalg import splu

def adjoint(d,hz):
    g,c,ix,nodes=[d[k] for k in ('g','c','ix','nodes')]
    n,p=len(nodes),g.shape[1]
    # Columns are rate read, rate at angle sampler release, and angle read.
    reads=[('q',.9),('q',0),('y',.4)]
    k=len(reads)
    active=np.unique(ix[0,np.any(c!=0,axis=1)])
    r=len(active)
    b=2*r
    c=c*F*p
    lhs=g+1.5*c
    taps={round(p*t):(i,list(nodes).index(key+'p'),list(nodes).index(key+'m'))
          for i,(key,t) in enumerate(reads)}

    def back(initial,measure=False):
        x,y=initial[:r],initial[r:]
        if measure:history=np.empty((p,n,len(hz),k),complex)
        for s in reversed(range(p)):
            a=csc_matrix((lhs[:,s],ix),shape=(n,n))
            h=csc_matrix((c[:,s],ix),shape=(n,n))
            h.eliminate_zeros()
            rhs=h.T[:,active]@(2*x-.5*y)
            if s in taps:
                j,u,v=taps[s]
                cols=slice(j,k*len(hz),k) if measure else b+j
                rhs[u,cols]+=p
                rhs[v,cols]-=p
            sol=splu(a).solve(rhs,trans='T')
            if measure:
                re,im=np.hsplit(sol,2)
                history[s]=(re+1j*im).reshape(n,len(hz),k)
            y,x=x,sol[active]
        return history if measure else np.vstack((x,y))

    mat=back(np.eye(b,b+k))
    z=np.exp(-2j*np.pi*hz/F)
    future=np.hstack([np.linalg.solve(np.eye(b)-w*mat[:,:b],w*mat[:,b:]) for w in z])
    hist=back(np.hstack((future.real,future.imag)),True)
    closed=hist[:2,active].reshape(b,len(hz),k)*z[None,:,None]
    err=np.max(abs(closed.reshape(future.shape)-future))/np.max(abs(future))
    if not err<1e-5:raise ArithmeticError(err)
    return hist,err

def spectra(d,hz):
    h,err=adjoint(d,hz)
    p=len(h)
    src,dst,dens,ef=[d[k] for k in ('src','dst','dens','ef')]
    q=np.fft.fftfreq(p)*p
    stage=np.array(['.xy.' in s for s in d['names']])
    assert np.all(stage ^ np.array(['.xq.' in s for s in d['names']]))
    for j,f in enumerate(hz):
        a=np.pad(h[:,:,j],((0,0),(0,1),(0,0)))
        # The last two reads belong to the following clock period.
        a[:,:,1:]*=np.exp(2j*np.pi*f/F)
        a*=np.exp(2j*np.pi*f/F*np.arange(p)/p)[:,None,None]
        u=(a[:,src]-a[:,dst])*np.sqrt(dens[:,:,None])
        S=[]
        for group in (False,True):
            sel=stage==group
            white=u[:,sel&(ef==0)].reshape(-1,3)
            color=sel&(ef!=0)
            v=np.fft.ifft(u[:,color],axis=0)
            v/=abs(f+F*q[:,None,None])**(.5*ef[None,color,None])
            v=v.reshape(-1,3)
            S.append(white.T@white.conj()/p+v.T@v.conj())
        yield f,np.array(S),err

def compute(p,steps):
    folder=dump(p)
    with np.load(folder/'orbit.npz') as z:d=dict(z)
    rows=[]
    for f,S,err in spectra(d,np.geomspace(1.96,196000,5*steps+1)):
        out=dict(phases=p,Hz=f,residual=err)
        for tag,s in zip(('q','y','sum'),[*S,S.sum(axis=0)]):
            assert np.linalg.eigvalsh(s).min()>-1e-10*np.trace(s).real
            for i,x in enumerate('ray'):
                out[tag+'_'+x]=s[i,i].real
                for j in range(i+1,3):
                    name=tag+'_'+x+'ray'[j]
                    out[name+'_re']=s[i,j].real
                    out[name+'_im']=s[i,j].imag
        rows.append(out)
    write(f'joint{p}.csv',rows)
    print(p,rows[0],flush=True)
if __name__=='__main__':
    compute(int(sys.argv[1]),int(sys.argv[2]))
