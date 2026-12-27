"""Independent nonlinear DAC characterization. No monotonicity assumption."""
from spot import *

def find(row):
    seed=int(row['seed'])
    raw=int(row['dac'])
    gain=1+float(row['train_gain_ppm'])*1e-6
    target=float(row['train_back_mV'])*1000+2000*float(row['train_zero_uV'])/gain
    options=[]
    for k in range(max(0,raw-16),min(1024,raw+17)):
        r=point(('tt_mm',1.8,27,seed,k))
        if r['status']!='ok':raise ValueError(r)
        options.append(r)
    best=min(options,key=lambda r:abs(r['uV']-target))
    old=next(r for r in options if r['code']==raw)
    return dict(seed=seed,target_uV=target,initial=raw,selected=best['code'],
                initial_error_uV=old['uV']-target,selected_error_uV=best['uV']-target,
                power_uW=best['power_uW'],reverse_steps=sum(np.diff([r['uV'] for r in options])<0))
if __name__=='__main__':
    with ThreadPoolExecutor(4) as pool:save('remap.csv',list(pool.map(find,read('calibration.csv'))))
