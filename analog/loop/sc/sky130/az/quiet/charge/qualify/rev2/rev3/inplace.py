"""Calibrate against the actual loaded references of the same mismatched cell."""
from fast import *

def lookup(seed,point,k,transient_op=True):
    a=experiment(point,seed,Code(146,k),linear=False,fastbank=True,flip=True,mode='sparse',steps=300,transient_op=transient_op)
    a=a[:a.index('.control')]
    a=[l for l in a if not l.startswith('.save ')]
    a+=['.save v(backp) v(backm)']+control('op',['v(backp)','v(backm)'])
    _,z=spice(a,seed)
    return 1e6*(z[-1,1]-z[-1,2])

def test(seed,transient_op=True):
    point=('tt_mm',1.8,27,'base')
    def run(code=Code(),amp=1,holdlevel=1):
        r=result(dict(point=point,seed=seed,mode='sparse',steps=300,flip=True,
                      linear=False,fastbank=True,transient_op=transient_op,code=code,amp=amp,holdlevel=holdlevel))
        if r['status']!='ok':raise ValueError(r)
        return r
    with ThreadPoolExecutor(2) as pool:
        fut=pool.submit(run,Code(),.6,.7)
        train=run()
        before=fut.result()
        gain=1+train['gain_ppm']*1e-6
        target=1000*train['back_mV']+2000*train['zero_uV']/gain
        bank=pick(coupling(146)-train['drift_ppm'])
        # Approximate the code, then measure nearby points without assuming order.
        center=int(np.clip(round(511.5+target/8.55),0,1023))
        lookup_table={512:lookup(seed,point,512,transient_op)}
        assert abs(lookup_table[512]-train['back_mV']*1000)<.2
        for j in range(2):
            for k in range(max(0,center-3),min(1024,center+4)):
                if k not in lookup_table:lookup_table[k]=lookup(seed,point,k,transient_op)
            center=int(np.clip(round(center+(target-lookup_table[center])/8.55),0,1023))
        best=min(lookup_table,key=lambda k:abs(lookup_table[k]-target))
        save(('lookup' if transient_op else 'alternate_lookup')+f'{seed}.csv',[dict(code=k,uV=v,target=target) for k,v in sorted(lookup_table.items())])
        print(seed,bank,best,lookup_table[best],target,flush=True)
        after=run(Code(bank,best),.6,.7)
    save(('physical' if transient_op else 'alternate')+f'{seed}.csv',[train,before,after])
    assert abs(lookup_table[best]-after['back_mV']*1000)<.2
    np.testing.assert_allclose([before['cs_fF'],after['cs_fF']],train['cs_fF'],rtol=1e-10)
    row=dict(seed=seed,bank=bank,dac=best,cs_fF=train['cs_fF'])
    for tag,r in [('train',train),('before',before),('after',after)]:
        for k in ('zero_uV','gain_ppm','drift_ppm','hold_uV','pre_ppm','power_uW','back_mV'):
            row[tag+'_'+k]=r[k]
    row['scaled_gain_ppm']=(after['gain_ppm']-train['gain_ppm'])/gain
    return row

if __name__=='__main__':
    if 'alternate' in sys.argv:
        for seed in (302,304):test(seed,False)
        sys.exit(0)
    with ThreadPoolExecutor(2) as pool:
        save('loaded.csv',list(pool.map(test,(301,302))))
