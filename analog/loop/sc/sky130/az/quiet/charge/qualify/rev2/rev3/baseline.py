"""Same 17 clocks, levels, codes selected with the revision 2 algorithm."""
from fast import *
from calibrate import trim
def compare(seed):
    def test(d=final,amp=1,holdlevel=1):
        r=result(dict(point=('tt_mm',1.8,27,'base'),seed=seed,mode='sparse',steps=300,
                      ref=True,design=d,amp=amp,holdlevel=holdlevel))
        assert r['status']=='ok'
        return r
    train=test()
    d=trim(train)
    x=test(final,.6,.7)
    y=test(d,.6,.7)
    row=dict(seed=seed,bank=d.bank,offset_mV=d.offset*1000,cs_fF=train['cs_fF'])
    for label,r in [('train',train),('before',x),('after',y)]:
        assert abs(train['cs_fF']-r['cs_fF'])<1e-8
        for k in ('zero_uV','gain_ppm','drift_ppm','hold_uV','pre_ppm','power_uW'):
            row[label+'_'+k]=r[k]
    row['scaled_gain_ppm']=(y['gain_ppm']-train['gain_ppm'])/(1+train['gain_ppm']*1e-6)
    return row

if __name__=='__main__':
    with ThreadPoolExecutor(4) as pool:save('baseline.csv',list(pool.map(compare,range(301,305))))
