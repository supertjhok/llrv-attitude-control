"""Full macro checks on a held control word, including discarded data pins."""
from hardware import *
# Control readback is independent of the transient integrator measurements.
def inspect(job):
    c,v,t,word=job
    a=rails(c,v,t)+['.option sparse reltol=2e-5 vntol=1e-6 abstol=1e-11',
        'VtapP tapp vc 0.05','VtapM tapm vc -0.05']
    for k in 'pm':
        a.extend([f'Rmid{k} mid{k} vc 1T',cap('pick'+k,'pick'+k,'mid'+k,2.5),cap('inj'+k,'mid'+k,'vc',2.5)])
    a=hardware(a,word,v,flip=True,linear=True)
    nodes=['v(q'+k+')' for k in word.bits()]+['v(pickp)','v(pickm)','v(backp)','v(backm)','i(Vsup)']
    a+=['.save '+' '.join(nodes)]+control('tran 2n 500n 0 2n',nodes)
    _,z=spice(a,timeout=360)
    val=z[-1,1:23]
    print(c,word,list(word.bits().values()),np.round(val/v,3),z[-1,23:],flush=True)
    assert np.max(abs(val/v-list(word.bits().values())))<.05
    pol=(z[-1,23]-z[-1,24])/.1
    assert abs(pol-np.sign(word.bank))<.01
    return dict(corner=c,V=v,C=t,bank=word.bank,dac=word.dac,
           worst_pin_error_mV=1e3*max(abs(val-v*np.array(list(word.bits().values())))),polarity=pol,
           reference_mV=1e3*(z[-1,25]-z[-1,26]),power_uW=-1e6*v*z[-1,27])
if __name__=='__main__':
    with ThreadPoolExecutor(3) as pool:
        save('registers.csv',list(pool.map(inspect,[('tt',1.8,27,Code(146,512)),('ss',1.62,-40,Code(-255,250)),('fs',1.98,125,Code(0,800))])))
