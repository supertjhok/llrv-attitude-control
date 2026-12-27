"""Short in-circuit confirmation of nonlinear ladder operation at midscale."""
from hardware import *

def setup():
    a=experiment(linear=False,flip=True)

    return ['tran 5n 5.05u 0 5n' if l.startswith('tran ') else l for l in a]

if __name__=='__main__':
    a=setup()
    (HERE/'poly_cell.cir').write_text(('\n'.join(a)+'\n').replace(str(PDK)+'/libs.tech','sky130A/libs.tech'))
    _,z=spice(a,timeout=360)
    t=z[:,0]*F
    assert t[-1]>=2
    u=1e6*(z[:,11]-z[:,12])
    save('nonlinear.csv',[dict(cycles=p,back_uV=np.interp(p,t,u),
         output_uV=np.interp(p,t,(z[:,1]-z[:,2])*1e6)) for p in (.9,.93,1.9,1.93)])
