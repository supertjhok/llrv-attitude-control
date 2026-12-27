"""Sweep codes with the two latch inverters driven directly."""
from hardware import *

def dcdeck(c='tt',v=1.8,t=27,poly=False):
    a=rails(c,v,t)+['.option sparse','Vcount count 0 0','Vdacrail vdd av 0','Vregrail vdd dv 0']
    registers(a,Code(),v,hold=False)
    for j,l in enumerate(a):
        if l.startswith('Vdatd'):
            k=int(l.split()[0][5:])
            a[j]=f'Bpin{k} datad{k} 0 v={v}*(floor(v(count)/{2**k})-2*floor(v(count)/{2**(k+1)}))'
    ladder(a)
    if not poly:a=linearize(a)
    return a+['.save v(backp) v(backm) i(Vsup)']+control('dc Vcount 0 1023 1',['v(backp)','v(backm)','i(Vsup)'])

def check(case):
    c,v,t,seed,*poly=case
    msg,z=spice(dcdeck(c,v,t,*poly),seed,timeout=360)
    assert len(z)==1024
    u=(z[:,1]-z[:,2])*1e6
    step=(u[-1]-u[0])/1023
    assert step>0
    dnl=np.diff(u)/step-1
    inl=(u-u[0])/step-np.arange(1024)
    print(case,step,dnl.min(),dnl.max(),flush=True)
    return [dict(corner=c,V=v,C=t,seed=seed,code=j,uV=val,power_uW=-v*z[j,3]*1e6,
                 dnl=dnl[j-1] if j else 0,inl=inl[j]) for j,val in enumerate(u)]

if __name__=='__main__':
    cases=[('tt',1.8,27,1),('ss',1.62,-40,1),('fs',1.98,125,1)]+[('tt_mm',1.8,27,i) for i in (301,302,303,304)]
    with ThreadPoolExecutor(5) as pool: save('dac.csv',[r for rows in pool.map(check,cases) for r in rows])
