"""Compare actual output vectors with the isolated, uninstrumented fork."""
from devices import *
from time import perf_counter

def check(n,bands,p):
    rows=[]
    a=joint(p) if n==2 else convert(cfg.deck(p=p))
    i=next(i for i,l in enumerate(a) if l.startswith('.pnoise'))
    a[i]=a[i].replace('lin 1 40000.0 40000.0','lin 3 1.96 196000').replace('lin 1 40000 40000','lin 3 1.96 196000')
    z=a[i].split()
    z[5]=str(bands+1)
    a[i]=' '.join(z)
    if n==2:
        a.insert(i+2,'+ jitterevent p1 measure=timesampled trigger=[yp ym] samplephase=0.4')
        j=next(i for i,l in enumerate(a) if l.startswith('wrdata'))
        a[j]+=' p1_sample_psd p1_sample_rms'
    for fast in (False,True):
        deck=a.copy()
        deck.insert(deck.index('run'),('set' if fast else 'unset')+' pnoise_separable')
        t=perf_counter()
        msg,data=spice(deck)
        dt=perf_counter()-t
        assert ('separable source laws enabled' in msg)==fast and len(data)==3 and np.isfinite(data).all()
        assert 'PSS periodic operating point retained' in msg and 'folding '+str(2*bands+1)+' sidebands' in msg
        print(n,bands,fast,dt,flush=True)
        if not fast:
            ref,slow=data,dt
    np.testing.assert_allclose(data,ref,rtol=1e-9,atol=0)
    for r,s in zip(ref,data):
        for j in range(n):
            k=2*j+1
            assert r[k]>0
            rows.append(dict(stages=n,M=bands,phases=p,event=j,Hz=s[0],direct_s=slow,separable_s=dt,
                          PSD=r[k],fast_PSD=s[k],rms=r[k+1],fast_rms=s[k+1]))
    return rows
if __name__=='__main__':
    print(NG)
    rows=[]
    for job in ((1,6,1024),(2,3,1280),(1,26,1024)):
        rows+=check(*job)
        write('speed.csv',rows)
