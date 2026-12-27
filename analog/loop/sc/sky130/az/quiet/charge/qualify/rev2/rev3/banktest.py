"""Force divider mids away from VC and measure each actual segment after write."""
from hardware import *

def test(job):
    point,word,dv,low=job
    c,v,t,_=point
    a=rails(c,v,t)+['.option sparse vntol=1e-6 abstol=1e-11',
        'VtapP tapp vc 0.05','VtapM tapm vc -0.05']
    nodes=[]
    for side,sign in [('p',1),('m',-1)]:
        a.append(f'Vmid{side} mid{side} vc PWL(0 0 120n 0 121n {sign*dv})')
        nodes.extend(f'v(bank{side}{j})' for j in range(9))
    a=hardware(a,word,v,blocks='b',flip=True,fastbank=low=='sized')
    if low is True:
        a=[l.replace('pfet_01v8 ','pfet_01v8_lvt ').replace('l=0.15 ','l=0.35 ') if l.startswith('Xsel') and 'pfet_' in l else l for l in a]
    a+=['.save '+' '.join(nodes)]+control('tran 1n 800n 0 1n',nodes)
    _,z=spice(a)
    assert z[-1,0]>=799e-9
    u=np.array([word.bits()[f'b{j}'] for j in range(9)])*dv
    err=abs(z[:,1:]-v/2-np.r_[u,-u])
    print(c,word.bank,err[-1].max(),np.argmax(err[-1]),flush=True)
    failed=np.flatnonzero(np.max(err,axis=1)>dv*.01)
    return dict(corner=c,V=v,C=t,bank=word.bank,step_mV=dv*1000,p_lvt=low,max_error_uV=err[-1].max()*1e6,
                settle_1pct_ns=(max(0,z[failed[-1]+1,0]*1e9-120) if len(failed) and failed[-1]+1<len(z)
                                else ('unsettled' if len(failed) else 0)))
if __name__=='__main__':
    jobs=[(p,Code(k),.1,False) for p in (tt,cold,hot) for k in (0,146,-365,511)]
    jobs.extend((cold,Code(k),dv,low) for low in (False,True,'sized') for k,dv in [(14,.012),(146,.0013),(-365,.0005),(511,.0004),(511,.1)])
    with ThreadPoolExecutor(3) as pool:save('selectors.csv',list(pool.map(test,jobs)))
