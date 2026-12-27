from charge400 import *
def events(name,source):
    with np.load(source/'orbit.npz') as z:d=dict(z)
    p=d['dens'].shape[0]
    groups=np.array([group(n) for n in d['names']])
    rows=[]
    def record(f,a):
        v=np.pad(a,((0,0),(0,1)))
        power=abs(v[:,d['src']]-v[:,d['dst']])**2*d['dens']/p
        for k in ('TRACK','CLAMP','Packet switches','NULL'):
            select=(groups==k)&(d['ef']==0)
            scores=power[:,select].sum(axis=1)
            idx=np.searchsorted(np.cumsum(scores)/scores.sum(),[.05,.5,.95])
            rows.append(dict(name=name,group=k,V2_Hz=scores.sum(),phase05=idx[0]/p,median=idx[1]/p,phase95=idx[2]/p,peak=np.argmax(scores)/p))
    power,err=solve(d,np.array([1.96]),observe=record)
    for r in rows:
        r['pct']=100*r['V2_Hz']/power.sum()
        np.testing.assert_allclose(r['V2_Hz'],power[(groups==r['group'])&(d['ef']==0)].sum(),rtol=1e-10)
    save(f'events_{name}.csv',rows)
if __name__=='__main__':events('ref',ROOT/'runs'/'opt5120')
