from scipy.integrate import trapezoid
from lab import *
def group(full):
    if not full.startswith('onoise.m.'):return 'Resistors'
    n=full.split('.')[2][1:]
    if n.startswith('link'):return 'TRACK'
    if n.startswith('fix'):return 'CLAMP'
    if n.startswith('null'):return 'NULL'
    if n.startswith('in'):return 'Input flicker' if full.endswith('1overf') else 'Input other'
    if n.startswith('top'):return 'PMOS source'
    if n.startswith(('cas','pc')):return 'Cascodes'
    if n.startswith(('start','swinit')):return 'Reset'
    if n.startswith('sw'):return 'Packet switches'
    if n.startswith(('sense','ret')):return 'Return switches'
    return 'Bias and CMFB'
def load(tag,method='bdf2_4'):
    with np.load(ROOT/'runs'/tag/(method+'.npz')) as d:return dict(d)
def record(tag,method):
    d=load(tag,method)
    f,n,p=d['hz'],d['names'],d['psd']
    v=trapezoid(p,f,axis=1)*1e12
    return dict(case=tag,method=method,rms_uV=np.sqrt(v.sum()),residual=float(d['res']))
def report(method='bdf2_4'):
    devices=[];bands=[];sources=[]
    for tag,m in [('native','native'),('optM26','native'),('base10240','bdf2_4'),('opt10240','bdf2_4'),('base5120',method),('opt5120',method),('base5120','full'),('opt5120','full')]:
        path=ROOT/'runs'/tag/(m+'.npz')
        if not path.exists():continue
        d=load(tag,m)
        hz,names,p=d['hz'],d['names'],d['psd']
        v=trapezoid(p,hz,axis=1)*1e12
        base=dict(case=tag,method=m)
        for name,power in zip(names,v):
            devices.append(dict(**base,source=name,group=group(name),uV2=power))
        groups=np.array([group(k) for k in names])
        rows=[]
        for k in sorted(set(groups)):
            mask=groups==k
            r=v[mask].sum()
            rows.append(dict(**base,group=k,rms_uV=np.sqrt(r),share=100*r/v.sum(),low=100*p[mask,0].sum()/p[:,0].sum(),high=100*p[mask,-1].sum()/p[:,-1].sum()))
        rows.sort(key=lambda r:-r['share'])
        print(tag,round(np.sqrt(v.sum()),3),[(r['group'],round(r['share'],2),round(r['low'],2)) for r in rows[:8]])
        sources.extend(rows)
        for i,f in enumerate(hz):
            bands.append(dict(**base,hz=f,V2_Hz=p[:,i].sum(),**{k:p[groups==k,i].sum() for k in sorted(set(groups))}))
    write('device.csv',devices);write('budget.csv',sources);write('spectrum.csv',bands)
if __name__=='__main__':
    report('bdf2_16')
    rows=[record(k,'native') for k in ('native','optM16','optM26')]
    for k in ['dump','az44','switch','pair','load2','both','combined','wide','large','cap5','cap7','cap10','cap14','cap20','cap28','base2560','opt2560','base5120','opt5120','base10240','opt10240']:
        rows.append(record(k,'bdf2_4'))
        if k.endswith('5120'):
            for method in ['bdf1_4','bdf2_16','full']:rows.append(record(k,method))
    for tag in ['opt5000','base5000']:
        if (ROOT/'runs'/tag/'bdf2_4.npz').exists():rows.append(record(tag,'bdf2_4'))
    write('convergence.csv',rows)
