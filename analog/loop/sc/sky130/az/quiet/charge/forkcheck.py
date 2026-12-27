"""Compare the optional separable path against the unaccelerated evaluator."""
from charge400 import *
from time import perf_counter
def check(m):
    results=[]
    for fast in (False,True):
        deck=base.deck(p=1024)
        j=next(i for i,x in enumerate(deck) if x.startswith('.pnoise'))
        deck[j]=f'.pnoise 400000 2e-5 op 1024 {m+1} 40 2 mode driven op none lin 3 1.96 196000 noisetype=sampled'
        start=perf_counter()
        out=sim(f'fork_{m}_{fast}',deck,fast=fast)
        with np.load(out/'native.npz') as d:results.append((perf_counter()-start,dict(d)))
    (slow,a),(fast,b)=results
    assert np.array_equal(a['hz'],b['hz'])
    def matrix(data,keys):
        parts=dict(zip(data['names'],data['psd']))
        return np.array([parts.get(k,np.zeros(3)) for k in keys])
    keys=sorted(set(a['names'])|set(b['names']))
    x,y=matrix(a,keys),matrix(b,keys)
    np.testing.assert_allclose(x,y,rtol=1e-6,atol=1e-26)
    return [dict(M=m,Hz=f,normal_s=slow,fast_s=fast,normal_psd=u.sum(),fast_psd=v.sum(),
          fraction_l1=abs(u-v).sum()/u.sum()) for f,u,v in zip(a['hz'],x.T,y.T)]
if __name__=='__main__':save('fork_check.csv',check(6)+check(26))
