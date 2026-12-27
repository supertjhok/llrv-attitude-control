"""Direct two-stage pitch netlists, and a sustained zero-input hold."""
from scipy.integrate import trapezoid
from designs import *
from chip import head
def pair(cfg):
    deck=head('tt',27)+['.option abstol=1e-11 vntol=1e-6','.param T=2.5e-06','Vup up vc .18','Vum um vc -.18']
    one=cfg.deck(cycles=48)
    for k in 'qy':
        deck.append(f'.subckt stage{k} vdd vc vinp vinm op om')
        for line in one[one.index('Vcm vc 0 .9')+1:one.index('.control')]:
            if line.startswith(('.param','Vvin')):continue
            if line.startswith('Ersti '):line='Vrsti rsti 0 PWL(0 0 {0.06*T} 0 {0.06*T+1n} 1.8)'
            if k=='y' and 'PULSE(' in line:line=line.replace('*T-0.5n','*T+0.5*T-0.5n')
            deck.append(line.replace('null','autoz'))
        deck.append('.ends')
    deck+=['Xq vdd vc up um qp qm stageq','Xy vdd vc qp qm yp ym stagey']
    return deck+control('tran 25n 121.2u 0 25n',['v(qp)','v(qm)','v(yp)','v(ym)','i(Vsup)'])
def test(k):
    cfg=designs[k]
    deck=pair(cfg)
    (HERE/(k+'.cir')).write_text('\n'.join(deck).replace(str(PDK)+'/libs.tech','sky130A/libs.tech'))
    z=run(deck,'lf_pair')
    t=z['time']*F
    assert abs(t[-1]-48.48)<1e-6
    use=(t>=4)&(t<=48)
    power=-1.8e6*trapezoid(z['i(Vsup)'][use],t[use])/np.ptp(t[use])
    i=np.arange(48)
    q,y=[np.interp(i+d,t,(z[f'v({k}p)']-z[f'v({k}m)'])/.36) for k,d in [('q',.9),('y',1.4)]]
    print('pair',k,power,q[-1],y[-1],flush=True)
    return [dict(name=k,cycle=j,rate=a,angle=b,ideal_q=j/2000,ideal_y=j*(j+1)/8e6,power_uW=power) for j,a,b in zip(i+1,q,y)]
if __name__=='__main__':
    with ThreadPoolExecutor(3) as pool:save('chain.csv',[r for group in pool.map(test,('shortR','mixR','bank6R')) for r in group])
