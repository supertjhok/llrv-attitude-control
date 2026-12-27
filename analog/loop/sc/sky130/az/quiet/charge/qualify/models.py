"""Balanced 400 kHz qualification on the installed SKY130A library."""
from pathlib import Path
import sys, tempfile, subprocess, os, csv
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D.parent))
from cascade import pair, designs, F, PDK, control, np
from chip import NG,head
from probes400 import settled
from concurrent.futures import ThreadPoolExecutor
cfg=designs['mixR']
def write(name,rows):
    with (D/name).open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)

def spice(deck,seed=1,timeout=160):
    with tempfile.TemporaryDirectory(prefix='sc-qual-') as t:
        path=Path(t)
        (path/'.spiceinit').write_text(f'set ngbehavior=hsa\nset skywaterpdk\nset ng_nomodcheck\nset num_threads=1\noption klu\nsetseed {seed}\n')
        (path/'test.cir').write_text('\n'.join(deck)+'\n')
        p=subprocess.run([NG,'-b','test.cir'],cwd=t,capture_output=True,timeout=timeout)
        msg=(p.stdout+p.stderr).decode(errors='replace')
        if p.returncode or 'aborted' in msg.lower() or 'error:' in msg.lower():
            raise ValueError(msg[-520:])
        return msg,np.loadtxt(path/'trace.dat',skiprows=1,ndmin=2) if (path/'trace.dat').exists() else None

def cap(name,a,b,w,n=1):
    return f'Xcap{name} {a} {b} sky130_fd_pr__cap_mim_m3_1 w={w:.11g} l={w:.11g} m={n} mf={n}'
def width(ff):return .025+(np.sqrt(.76**2+8*ff)-.76)/4
def probe(corner,seed):
    deck=head(corner)+[cap('s','vdd','0',5),cap('f','vdd','0',5,2000),cap('b','vdd','0',5)]
    deck+=['.control','op','set numdgt=14','print @c.xcapf.c1[capacitance] @c.xcapf.c1[m] @c.xcaps.c1[capacitance] @c.xcapb.c1[capacitance] @r.xcapf.rs1[resistance] @r.xcapf.rs1[m]','quit','.endc','.end']
    return spice(deck,seed)[0]
if __name__=='__main__':
    for co,s in [('tt',1),('tt_mm',2),('tt_mm',3),('tt_mm',2)]:print(probe(co,s)[-900:])
