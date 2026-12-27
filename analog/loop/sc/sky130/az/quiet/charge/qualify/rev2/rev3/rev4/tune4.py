"""One in-situ offset/return trim followed by an independent level check."""
from bench4 import *
from time import sleep
P=('tt_mm',1.8,27,'base')
sense='equal' in sys.argv
prefix='eq_' if sense else ''
def reference(k):
    a=cell(point=P,seed=302,boost=4,delay=4,sense=sense,code=Code(146,k))
    a=[l for l in a[:a.index('.control')] if not l.startswith('.save')]
    _,z=spice(a+['.save v(backp) v(backm)']+control('op',['v(backp)','v(backm)']),302)
    return (z[-1,1]-z[-1,2])*1e6

def choose(train):
    gain=1+float(train['gain_ppm'])*1e-6
    bank=pick(coupling(146)-float(train['drift_ppm']))
    target=float(train['back_uV'])+2000*float(train['zero_uV'])/gain
    center=int(np.clip(round(511.5+target/8.53),0,1023))
    table={512:reference(512)}
    assert abs(table[512]-float(train['back_uV']))<.2
    with ThreadPoolExecutor(3) as pool:
        for _ in range(2):
            keys=[k for k in range(max(0,center-3),min(1024,center+4)) if k not in table]
            table.update(zip(keys,pool.map(reference,keys)))
            center=int(np.clip(round(center+(target-table[center])/8.53),0,1023))
    k=min(table,key=lambda k:abs(table[k]-target))
    write(prefix+'codes4.csv',[dict(code=i,reference_uV=x,target_uV=target,selected=i==k) for i,x in sorted(table.items())])
    return Code(bank,k)

def validate(label,code):
    row=run(dict(label=label,point=P,seed=302,boost=4,delay=4,sense=sense,code=code,amp=.6,holdlevel=.7))
    write(prefix+label+'.csv',[row])
    return row

if __name__=='__main__':
    with ThreadPoolExecutor(1) as pool:
        before=pool.submit(validate,'untrimmed',Code())
        for i in range(260):
            path=D/('production.csv' if sense else 'final4.csv')
            rows=read(path) if path.exists() else []
            train=next((r for r in rows if r['label']==('mismatch' if sense else 'train')),None)
            if train:break
            sleep(4)
        assert train and train['status']=='ok'
        code=choose(train)
        print('programming',code,flush=True)
        after=validate('trimmed',code)
        assert after['status']==before.result()['status']=='ok'
        print('gain corrected ppm',(after['gain_ppm']-float(train['gain_ppm']))/(1+float(train['gain_ppm'])*1e-6))
