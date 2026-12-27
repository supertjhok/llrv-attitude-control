"""Direct differential connection of two input-AZ stages."""
from scipy.integrate import trapezoid
from tune import *
from chip import head

def cascade(s,cycles=48,level=1):
    f=s*2000
    deck=head('tt',27)+[f'.param T={1/f:.14g}',f'Vup up vc {level*SCALE}',f'Vum um vc {-level*SCALE}']
    if s==500:deck.insert(4,'.option abstol=1e-11 vntol=1e-6')
    opts=selected(s)
    one,_=build(**opts)
    for k in 'qy':
        deck.append(f'.subckt stage{k} vdd vc vinp vinm op om')
        for line in one[one.index('Vcm vc 0 .9')+1:]:
            if line.startswith(('.param','Vvin')):continue
            if line.startswith('Ersti '):
                line='Vrsti rsti 0 PWL(0 0 {0.06*T} 0 {0.06*T+1n} 1.8)'
            if k=='y' and 'PULSE(' in line:
                line=line.replace('*T-0.5n','*T+0.5*T-0.5n')
            # "null" has special meaning during XSPICE subcircuit expansion.
            deck.append(line.replace('null','autoz'))
        deck.append('.ends')
    deck+=['Xq vdd vc up um qp qm stageq','Xy vdd vc qp qm yp ym stagey']
    deck+=control(f'tran {1/f/100:.12g} {(cycles+.48)/f:.12g} 0 {1/f/100:.12g}',
                  ['v(qp)','v(qm)','v(yp)','v(ym)','i(Vsup)'])
    return deck

def portable(name,deck):
    (HERE/name).write_text('\n'.join(deck).replace(str(PDK)+'/libs.tech','sky130A/libs.tech'))

def chain(s):
    deck=cascade(s)
    portable(f'pitch_{s}.cir',deck)
    z=run(deck,'az_pair')
    t=z['time']*s*2000
    assert abs(t[-1]-48.48)<1e-5
    use=(t>=4)&(t<=48)
    power=-1.8e6*trapezoid(z['i(Vsup)'][use],t[use])/np.ptp(t[use])
    i=np.arange(48)
    q,y=[np.interp(i+d,t,(z[f'v({k}p)']-z[f'v({k}m)'])/.36) for k,d in [('q',.9),('y',1.4)]]
    print(s,power,q[-1],y[-1],flush=True)
    return [dict(S=s,cycle=j,rate=a,angle=b,ideal_q=j/2000,ideal_y=j*(j+1)/8e6,power_uW=power) for j,a,b in zip(i+1,q,y)]
if __name__=='__main__':
    with ThreadPoolExecutor(2) as p:
        save('chain.csv',[r for group in p.map(chain,[200,500]) for r in group])
