from circuit import *
from dac import dcdeck
def test(job):
    c,v,t,seed,k,leg,w=job
    a=change(dcdeck(c,v,t,True),False,leg,w)
    a[a.index('dc Vcount 0 1023 1')]=f'dc Vcount {k} {k} 1'
    a.insert(a.index('.control'),'.option noopiter vntol=1e-7 abstol=1e-11')
    row=dict(corner=c,V=v,C=t,seed=seed,code=k,leg=leg,w=w)
    try:
        _,z=spice(a,seed,timeout=45)
        row.update(status='ok',uV=(z[0,1]-z[0,2])*1e6,power_uW=-v*z[0,3]*1e6)
    except Exception as e:row.update(status=str(e)[-140:].replace('\n',' '))
    return row
if __name__=='__main__':
    with ThreadPoolExecutor(6) as pool:
        rows=list(pool.map(test,[(*p[:3],1,k,L,1.5) for p in (tt,cold,hot) for L in (240,239.8) for k in (0,511,512,683,1023)]))
    write('probe.csv',rows)
