"""TI PSpice libraries in LTspice, +/-15 V at 25 C. All paths relative to this study."""
import csv
import hashlib
from pathlib import Path
import os
import re
import subprocess
import sys
import zipfile
import numpy as np

HERE=Path(__file__).resolve().parent
PARENT=HERE.parent
WORK=HERE/'work'
VENDOR=HERE/'vendor'
sys.path.insert(0,str(PARENT))
from loop import Circuit,compile_kernel
from sweep import save,rms,DEG
from compare_spice import raw

CODES={'140':'SBOM493','189':'SBOMAE9','828':'SBOMAJ0'}
EXE=Path(os.environ.get('LTSPICE_EXE',Path(os.environ.get('LOCALAPPDATA','.'))/'Programs/ADI/LTspice/LTspice.exe'))
def extract():
    WORK.mkdir(exist_ok=True)
    rows=[]
    for model,code in CODES.items():
        z=VENDOR/(code+'.zip')
        name=f'OPAx{model}.LIB'
        with zipfile.ZipFile(z) as src:
            data=src.read(name)
        text=data.decode('latin1')
        if not re.search(rf'(?im)^\.subckt\s+OPAx{model}\s+IN\+ IN- VCC VEE OUT',text):
            raise ValueError('Unexpected pin order')
        (VENDOR/name).write_bytes(data)
        rows.append(dict(name=name,url='https://www.ti.com/lit/zip/'+code,
                 version=re.search('Model Version: (.*)',text)[1].strip(),
                 date=re.search(r'\* Date: (.*)',text)[1].strip(),
                 lib_sha256=hashlib.sha256(data).hexdigest()))
    save(HERE/'sources.csv',rows)


def design(speed):
    with (PARENT/'designs.csv').open() as f:
        return next(r for r in csv.DictReader(f) if r['goal']=='balanced' and int(r['S'])==speed)


def values(s,amps=None,lead='original'):
    row=design(s)
    parts=amps or tuple(row[k][3:] for k in ('A10','A5','A15','A1'))
    if isinstance(parts,str):
        parts=(parts,)*4
    r10,r15,c5,c1=map(float,(row['R10_ohm'],row['R15_ohm'],row['C5_nF'],row['C1_nF']))
    ci=(float(row['Ci10_pF']),float(row['Ci15_pF'])) if lead=='original' else ((0.,0.) if lead=='bare' else lead)
    return parts,r10,r15,c5*1e-9,c1*1e-9,ci


def net(s,amps=None,lead='original',limit=500,trip=.2,duration=102,ac=False,method='trap',ref=False):
    parts,r10,r15,c5,c1,ci=values(s,amps,lead)
    header=(PARENT/'candidate_200.cir').read_text()
    lines=[f'Bell pitch TI experiment {s}x  {parts}  lead pF {ci}',f'.param S={s}', '.temp 25']
    if not ref:
        lines+=['.include ../vendor/OPAx'+m+'.LIB' for m in sorted(set(parts))]
        lines+=['Vcc p 0 15','Vee m 0 -15']
    if ac:
        lines+=['Vcmd cmd 0 0 AC 1.6']
    else:
        lines+=[header[header.index('Vstep'):header.index('.subckt')].replace('.2u/S',f'{trip}u/S')]
    if ref:
        lines+=['Gq 0 rate thrust 0 {S*1u}','Cq rate 0 1u','Gtheta 0 attitude rate 0 {S*1u}','Ctheta attitude 0 1u',
                'Rdc1 rate 0 1e16','Rdc2 attitude 0 1e16']
    else:
        if not ac:
            # DC operating point with the two integration capacitors reset. Release immediately.
            lines+=['Vrst rst 0 PWL(0 1 {1n/S} 0)','.model reset SW(Ron=1 Roff=1e18 Vt=.5 Vh=.01)']
        for j,(label,src,ri,rf,cf) in enumerate([
                ('10','cmd',2*r10,r10,1e-11),('5','a10',.4/(s*c5),1e4/c5,c5),
                ('15','a5',r15,r15,1e-11),('1','a15',np.pi/(1.8*s*c1),1e4/c1,c1)]):
            n='n'+label
            y='a'+label
            lines+=[f'Ri{label} {src} {n} {ri:.15g}',f'Rf{label} {y} {n} {rf:.15g}',
                    f'Cf{label} {y} {n} {cf:.15g}',f'X{label} 0 {n} p m {y} OPAx{parts[j]}']
            if j%2:
                lines+=[f'Lreset{label} {y} {n} 1e12 Rser=1' if ac else f'Sreset{label} {y} {n} rst 0 reset']
            elif ci[j//2]>0:
                lines+=[f'Ci{label} {src} {n} {ci[j//2]:.10g}p']
        lines+=['Erate rate 0 a5 0 .5','Eatt attitude 0 a1 0 {pi/3.6}']
    lines+=[f'.options plotwinsize=0 numdgt=15 reltol=1e-6 method={method}']
    if ac:
        lines+=['.save V(rate) V(attitude) V(a10) V(a15)','.ac dec 50 .1 100Meg']
    else:
        lines+=['.save V(rate) V(attitude) V(switched) V(filt) V(thrust)'+('' if ref else ' V(a10) V(a15)'),
                f'.tran 0 {{{duration}/S}} 0 {{{limit}u/S}}']
    return '\n'.join(lines+['.end',''])


def run(tag,text,timeout=600):
    path=WORK/(tag+'.cir')
    path.write_text(text,encoding='ascii')
    for attempt in range(2):
        p=subprocess.run([str(EXE),'-b',path.name],cwd=WORK,timeout=timeout,
                         creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0) |
                                       getattr(subprocess,'BELOW_NORMAL_PRIORITY_CLASS',0))
        if p.returncode==0: break
        if attempt or p.returncode not in (0xC0000374,0xC0000005):
            raise RuntimeError(f'{tag} failed ({p.returncode}) '+path.with_suffix('.log').read_text(errors='replace')[-900:])
        print('Retry after LTspice exit',tag,p.returncode,flush=True)
    log=path.with_suffix('.log').read_text(errors='replace')
    if 'Total elapsed time' not in log or 'WARNING:' in log.upper() or 'ERROR:' in log.upper():
        raise RuntimeError(log[-900:])
    print(tag,re.search(r'Total elapsed time.*',log)[0],flush=True)
    return path.with_suffix('.raw')


if __name__=='__main__':
    extract()
