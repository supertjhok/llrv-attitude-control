"""Aggregate per-source powers and directly measured circuit trade-offs."""
from scipy.integrate import trapezoid
from designs import *
def rows(n):
    with (HERE/n).open() as f:return list(csv.DictReader(f))
def spectrum(k,p=5120,steps=16):
    src=ROOT/'runs'/'opt5120'/'full.npz' if k=='ref' else path(k,p)/f'spec2_{steps}.npz'
    with np.load(src) as data:return dict(data)
def stats(k):
    a=rows('holds.csv') if k!='ref' else rows('../holds.csv')
    if k=='ref':a=[dict(r,name=k,drift_ppm=r['result'],gain_bias=r['result']) for r in a if r['case']=='nominal']
    a={(r['kind'],float(r['value'])):r for r in a if r['name']==k}
    gain=lambda kind,x:float(a[kind,x]['gain_bias'])
    return dict(gain=(gain('level',1)-gain('level',-1))/2,bias_ppm=1e6*(gain('vos',.001)-gain('level',0)),
         **{name:float(a['pre',x]['drift_ppm']) for x,name in zip([.2,.6,1],['low','mid','high'])})
def summarize():
    bands=[];groups=[];out=[]
    for k,cfg in dict(ref=base,**designs).items():
        d=spectrum(k)
        f,v=d['hz'],d['psd']
        g=np.array([group(n) for n in d['names']])
        split=16
        assert np.isclose(f[split],19.6) and len(f)==81
        rms=lambda a,i,j:np.sqrt(trapezoid(a[i:j],f[i:j]))*1e6
        a=v.sum(axis=0)
        out.append(dict(name=k,**asdict(cfg),Cs_fF=size(cfg.unit),Cf_pF=cfg.cf/1000,mid_pF=cfg.mid/1000,area_mm2=cfg.area,
                LF_uV=rms(a,0,split+1),upper_uV=rms(a,split,None),total_uV=rms(a,0,None),**stats(k)))
        for j,h in enumerate(f):
            bands.append(dict(name=k,Hz=h,V2_Hz=a[j],**{u:v[g==u,j].sum() for u in sorted(set(g))}))
        for u in sorted(set(g)):
            b=v[g==u].sum(axis=0)
            groups.append(dict(name=k,group=u,LF_uV=rms(b,0,split+1),upper_uV=rms(b,split,None),total_uV=rms(b,0,None)))
    save('spectra.csv',bands);save('sources.csv',groups);save('designs.csv',out)
if __name__=='__main__':summarize()
