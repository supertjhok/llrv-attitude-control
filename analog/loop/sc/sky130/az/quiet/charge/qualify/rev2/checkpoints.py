from scipy.integrate import trapezoid
from final import *
def chain(point):
    a=pair_deck(final,*point)
    # Use the same integration settings as the portable deck.
    _,z=spice(a)
    t=z[:,0]*F
    assert t[-1]>48.4
    q,y=[np.interp(np.arange(48)+ph,t,(z[:,i]-z[:,i+1])/.36) for i,ph in [(1,.9),(3,1.4)]]
    c,v,temp,par=point
    return [dict(corner=c,V=v,C=temp,par=par,k=i,rate=r,angle=b,rate_ideal=i/2000,angle_ideal=i*(i+1)/8e6,
                 mean_power_uW=-v*1e6*trapezoid(z[:,5],t)/np.ptp(t)) for i,(r,b) in enumerate(zip(q,y),1)]
if __name__=='__main__':
    cases=(tt,cold,hot,('ss',1.62,-40,'all'))
    with ThreadPoolExecutor(4) as pool:save('chain.csv',[r for rows in pool.map(chain,cases) for r in rows])
    sweep('steps.csv',[('rev2',final,*p,1,n,m) for p in cases for n,m in [(1000,'sparse'),(1000,False),(2000,'sparse')]])
