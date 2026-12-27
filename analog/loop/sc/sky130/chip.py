"""SKY130 differential, cascoded OTA. Values in um for PDK subcircuits."""
from pathlib import Path
import os, subprocess, tempfile, hashlib, csv
import numpy as np
ROOT=Path(__file__).resolve().parent
CACHE=ROOT/'runs'
PDK=Path(os.environ.get('SKY130A',Path.home()/'.ciel/sky130A')).resolve()
NG=os.environ.get('NGSPICE','ngspice')

def mos(name,kind,d,g,s,w,l,body=None):
    b=body or ('vdd' if kind=='p' else '0')
    return f'X{name} {d} {g} {s} {b} sky130_fd_pr__{kind}fet_01v8 w={w:g} l={l:g} ad={w*.29:g} as={w*.29:g} pd={2*(w+.29):g} ps={2*(w+.29):g}'

def ota(cm=True,vos=0,skew=0,bn=1.12,bp=.42,ib=20,top=32):
    l=[f'Iref vdd nb {ib}u',mos('ref','n','nb','nb','0',16,1),
       mos('tail','n','tail','nb','0',32,1),f'Vbn bn 0 {bn}',f'Vbp bpc 0 {bp}',
       f'Verr gate xp {vos}',mos('pload','p','ctrl','ctrl','vdd',32,1),
       mos('pload2','p','aux','aux','vdd',32,1)]
    for k in 'pm':
        x='gate' if k=='p' else 'xm'
        o='o'+k
        l += [mos('in'+k,'n','a'+k,x,'tail',32*(1+skew if k=='p' else 1),1),
              mos('cas'+k,'n',o,'bn','a'+k,24,.6),
              mos('top'+k,'p','b'+k,'ctrl','vdd',top,1),
              mos('pc'+k,'p',o,'bpc','b'+k,48,.6),
              mos('ct'+k,'n','ct'+k,'nb','0',16,1),
              mos('cm'+k,'n','aux','sense' if cm else 'vc','ct'+k,8,1),
              f'Ravg{k} {o} sense 100Meg',f'Cavg{k} {o} sense 2p',
              mos('cr'+k,'n','ctrl','vc','ct'+k,8,1),
              f'Cl{k} {o} 0 1p']
    return l

def head(corner='tt',temp=27,fine=False):
    return ['LLRV SKY130A sampled analog solver',f'.lib "{PDK}/libs.tech/ngspice/sky130.lib.spice" {corner}',
            f'.temp {temp}', '.option method=gear maxord=2 itl4=100 gmin=1e-14 '+('reltol=8e-6 abstol=1e-14 vntol=1e-8 sparse' if fine else 'reltol=2e-5 abstol=1e-14 vntol=1e-8'),
            'Vsup vdd 0 1.8','Vcm vc 0 .9']

def control(analysis,signals):
    return ['.control','set wr_singlescale','set wr_vecnames','set numdgt=13',analysis,
            'wrdata trace.dat '+' '.join(signals), 'quit','.endc','.end','']

def run(lines,label='probe'):
    CACHE.mkdir(exist_ok=True)
    body='\n'.join(lines)
    key=hashlib.sha256((body+str(NG)).encode()).hexdigest()[:14]
    path=CACHE/(label+'_'+key+'.npz')
    if path.exists():
        with np.load(path) as a:return dict(a)
    with tempfile.TemporaryDirectory(prefix='llrv-') as d:
        cwd=Path(d)
        (cwd/'test.cir').write_text(body)
        (cwd/'.spiceinit').write_text('set ngbehavior=hsa\nset skywaterpdk\nset ng_nomodcheck\nset num_threads=1\noption klu\n')
        p=subprocess.run([NG,'-b','test.cir'],cwd=cwd,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=240)
        msg=p.stdout.decode(errors='replace')
        t=cwd/'trace.dat'
        if p.returncode or 'error:' in msg.lower() or 'aborted' in msg.lower() or not t.exists():
            (CACHE/(label+key+'.log')).write_text(msg)
            raise RuntimeError(msg[:450]+msg[-750:])
        names=t.open().readline().split()
        arr=np.loadtxt(t,skiprows=1,ndmin=2)
        assert len(names)==arr.shape[1] and np.isfinite(arr).all()
        data=dict(zip(names,arr.T))
        np.savez_compressed(path,**data)
        return data

def dc(**params):
    l=head(params.pop('corner','tt'))+ota(**params)
    l+=['Vdiff xp vc 0','Vneg xm vc 0','Xc op vc sky130_fd_pr__cap_mim_m3_1 w=4 l=4']
    return run(l+control('dc Vdiff -100u 100u 5u',['v('+k+')' for k in 'op om tail ap bp nb ctrl ctp'.split()]+['i(Vsup)']),'dc')

def write(name,rows):
    with (ROOT/name).open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=rows[0])
        w.writeheader()
        w.writerows(rows)
if __name__=='__main__':
    a=dc()
    for k,x in a.items():print(k,x[::10])
