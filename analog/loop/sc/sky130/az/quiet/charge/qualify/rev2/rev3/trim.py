"""Measure a macro, program it and retest at unseen signal levels."""
from fast import *

def program(r,table):
    # Reference errors subtract from the input. Units here are microvolts.
    gain=1+float(r['gain_ppm'])*1e-6
    target=1000*float(r['back_mV'])+2000*float(r['zero_uV'])/gain
    return Code(pick(coupling(int(r['bank']))-float(r['drift_ppm'])),
                int(np.argmin(abs(table-target))))

def test(seed):
    p=('tt_mm',1.8,27,'base')
    def runlevel(code=Code(),amp=1,holdlevel=1):
        return result(dict(point=p,seed=seed,mode='sparse',steps=300,flip=True,
                           code=code,amp=amp,holdlevel=holdlevel))
    table=np.array([float(r['uV']) for r in read('dac.csv') if r['corner']=='tt'])
    assert len(table)==1024
    train=runlevel()

    if train['status']!='ok':return train
    code=program(train,table)
    print(seed,code,flush=True)
    before=runlevel(Code(),.6,.7)
    after=runlevel(code,.6,.7)
    save(f'check{seed}.csv',[train,before,after])
    if before['status']!='ok' or after['status']!='ok':
        return dict(seed=seed,status=before['status']+'/'+after['status'])
    np.testing.assert_allclose([before['cs_fF'],after['cs_fF']],train['cs_fF'],rtol=1e-10)
    row=dict(seed=seed,bank=code.bank,dac=code.dac,status='ok',cs_fF=train['cs_fF'])
    for tag,m in [('train',train),('before',before),('after',after)]:
        for k in ('zero_uV','gain_ppm','drift_ppm','hold_uV','pre_ppm','power_uW','back_mV'):
            row[tag+'_'+k]=m[k]
    row['scaled_gain_ppm']=(after['gain_ppm']-train['gain_ppm'])/(1+train['gain_ppm']*1e-6)
    return row

if __name__=='__main__':
    with ThreadPoolExecutor(4) as pool:
        save('calibration.csv',list(pool.map(test,range(301,305))))
