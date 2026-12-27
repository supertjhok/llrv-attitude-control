"""Use the nonlinear foundry resistors at representative DC codes."""
from dac import *

def point(job):
    c,v,t,seed,k=job
    a=dcdeck(c,v,t,True)
    j=a.index('dc Vcount 0 1023 1')
    a[j]=f'dc Vcount {k} {k} 1'
    a.insert(a.index('.control'),'.option noopiter vntol=1e-7 abstol=1e-11')
    row=dict(corner=c,V=v,C=t,seed=seed,code=k)
    try:
        _,z=spice(a,seed,timeout=35)
        assert len(z)==1 and z[0,0]==k
        row.update(status='ok',uV=(z[0,1]-z[0,2])*1e6,power_uW=-v*z[0,3]*1e6)
    except Exception as e:
        row.update(status=str(e)[-140:].replace('\n',' '))
    return row

if __name__=='__main__':
    jobs=[(*p[:3],1,k) for p in (tt,cold,hot) for k in (0,511,512,1023)]
    jobs+=[('tt_mm',1.8,27,i,k) for i,j in enumerate([436,693,438,513],301) for k in (511,512,j)]
    with ThreadPoolExecutor(4) as pool:save('spot.csv',list(pool.map(point,jobs)))
