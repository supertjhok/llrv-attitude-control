"""Decode differential noise generators and cross-check the native adjoint."""
from lab import *
from scipy.spatial import cKDTree

def decode(path,out,deck,a):
    m=int(next(l for l in deck if l.startswith('.pnoise')).split()[5])-1
    with (path/'matrix.bin').open('rb') as f:
        n,e,p=map(int,np.fromfile(f,'i4',3))
        ix=np.fromfile(f,'i4',2*e).reshape(2,e)-1
        g,c=np.fromfile(f,'f8',2*e*p).reshape(2,e,p)
        nodes=f.read().decode().splitlines()
    with (path/'density.bin').open('rb') as f:
        count=int(np.fromfile(f,'i4',1)[0])
        ef=np.fromfile(f,'f8',count)
        ar,ai=np.fromfile(f,'f8',2*n*(2*m+1)).reshape(2,-1,n)
        probes=np.fromfile(f,'f8',10*n).reshape(5,2,n)
        power=np.fromfile(f,'f8',5*count*p).reshape(p,5,count)
        names=f.read().decode().splitlines()
    assert len(names)==count and len(nodes)==n and np.isfinite(power).all()
    # Five independent complex loads give each unordered node pair a signature.
    # Exclude the redundant sum at the end of each device family.
    mask=np.array([not (i and names[i-1].startswith((l+'.',l+'_'))) for i,l in enumerate(names)])
    mask &= power.max(axis=(0,1))>0
    power=power[:,:,mask]
    names=np.array(names)[mask]
    ef=ef[mask]
    v=np.pad(probes,((0,0),(0,0),(0,1)))
    i,j=np.triu_indices(n+1,1)
    sig=np.sum((v[:,:,i]-v[:,:,j])**2,axis=1).T
    tree=cKDTree(sig/sig.sum(axis=1,keepdims=True))
    u=power.sum(axis=1)
    row=power[u.argmax(axis=0),:,np.arange(len(ef))]
    err,k=tree.query(row/row.sum(axis=1,keepdims=True))
    assert max(err)<1e-8,(names[err.argmax()],max(err))
    src,dst=i[k],j[k]
    dens=u/sig[k].sum(axis=1)
    residual=np.max(abs(power-dens[:,None,:]*sig[k].T),axis=(0,1))/u.max(axis=0)
    assert max(residual)<1e-8,(names[residual.argmax()],max(residual))
    phase=np.arange(p)/p
    adj=np.exp(-2j*np.pi*np.outer(phase,np.arange(-m,m+1)))@(ar+1j*ai)
    check=fold(adj,src,dst,dens,ef,a[0,0],2*m)
    np.testing.assert_allclose(sum(check),a[0,1],rtol=2e-6)
    print(out.name,n,e,p,len(names),'probe error',max(residual),'native PSD ratio',sum(check)/a[0,1],flush=True)
    np.savez_compressed(out/'orbit',ix=ix,g=g,c=c,nodes=nodes,src=src,dst=dst,dens=dens,ef=ef,names=names,check=check)

def fold(adj,src,dst,dens,ef,f,maxq=None):
    # adj includes the within-period offset rotation. Fold q by Fourier projection.
    p=len(adj)
    v=np.pad(adj,((0,0),(0,1)))
    a=(v[:,src]-v[:,dst])*np.sqrt(dens)
    white=ef==0
    psd=np.zeros(len(ef))
    psd[white]=np.mean(abs(a[:,white])**2,axis=0)
    harm=np.fft.ifft(a[:,~white],axis=0)
    q=np.fft.fftfreq(p)*p
    sel=slice(None) if maxq is None else abs(q)<maxq+.1
    psd[~white]=(abs(harm[sel])**2/abs(f+F*q[sel,None])**ef[None,~white]).sum(axis=0)
    return psd
