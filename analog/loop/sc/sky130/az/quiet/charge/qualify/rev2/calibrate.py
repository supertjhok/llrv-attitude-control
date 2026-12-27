"""One pass of reference and return calibration, verified at unseen levels."""
from final import *
import re

def read(file):
    with (ROOT/file).open() as f:return list(csv.DictReader(f))

def trim(r):
    gain=1+float(r['gain_ppm'])*1e-6
    # Symmetric discharge reference, 10-bit signed 10 uV steps.
    step=1e-5
    code=int(np.clip(round(float(r['zero_uV'])*1e-6*2000/gain/step),-512,511))
    bank=pick(coupling(final.bank)-float(r['drift_ppm']))
    return replace(final,bank=bank,offset=code*step)

def level_deck(d,amp,hold,deck):
    def scale(l,s):
        head,values=l.split('PWL(')
        a=values.strip(')').split()
        a[1::2]=[f'{float(x)*s:.13g}' for x in a[1::2]]
        return head+'PWL('+' '.join(a)+')'
    return d.apply([scale(l,amp) if l.startswith('Vvin') else
                    scale(l,hold) if l.startswith('Vpre') else l for l in deck])

def check(r):
    d=trim(r)
    job=(r['corner'],float(r['V']),int(r['C']),r['par'],int(r['seed']),500,'sparse',d.early)
    def test(d):return trial(job,lambda a:level_deck(d,.6,.7,a))
    x,y=test(final),test(d)
    o=dict(corner=job[0],V=job[1],C=job[2],par=job[3],seed=job[4],bank=d.bank,
           offset_mV=d.offset*1e3,trim_ppm=coupling(d.bank),status=x['status']+'/'+y['status'])
    if o['status']!='ok/ok':return o
    for k in ('cf_pF','csp_fF','csm_fF'):
        np.testing.assert_allclose([x[k],y[k]],float(r[k]),rtol=1e-10,atol=0)
    train=1+float(r['gain_ppm'])*1e-6
    for name,z in [('before',x),('after',y)]:
        gain=(1+z['gain_ppm']*1e-6)/.6
        o[name+'_gain_ppm']=(gain-1)*1e6
        o[name+'_zero_uV']=z['zero_uV']
        o[name+'_drift_ppm']=z['drift_ppm']
        o[name+'_hold_uV']=z['hold_offset_uV']
    o['scaled_gain_ppm']=(gain/train-1)*1e6
    return o

if __name__=='__main__':
    # Use numbered seeds, chosen before inspecting their mismatch errors.
    jobs=read('draws.csv')[:24]+[r for r in read('corners.csv') if
        (r['corner'],float(r['V']),int(r['C'])) in
        [('tt',1.8,27),('fs',1.98,125),('ss',1.62,-40),('ff',1.98,125),('tt',1.8,-40)]]
    with ThreadPoolExecutor(9) as pool:out=list(pool.map(check,jobs))
    save('calibration.csv',out)
    print('Calibration',len(out),sum(x['status']=='ok/ok' for x in out))
