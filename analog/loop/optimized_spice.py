"""Make standalone candidate decks. Check nominal compensated and uncompensated drifts."""
import os
import csv
from pathlib import Path
import numpy as np
from optimize import build
from loop import HERE,Circuit,compile_kernel
from compare_spice import RUNS,batch
from sweep import save, DEG


def deck(s,p,lead):
    template=(HERE/'pilot_hardware.cir').read_text()
    header=template[template.index('Vstep'):template.index('X10 cmd')]
    header=header.replace('cf=10p db=', 'ci=1a cf=10p db=').replace('Ri in n {ri}','Ri in n {ri}\nCi in n {ci}')
    net=f'Compensated Bell pitch hardware at S={s}. Regenerate values to change S.\n.param S={s}\n'+header
    for j,(label,(a,ri,rf,cf)) in enumerate(zip(['10 cmd a10','5 a10 a5','15 a5 a15','1 a15 a1'],p)):
        ci=lead[j//2] if j%2==0 else 1e-18
        net+=f'X{label} stage ri={ri:.14g} rf={rf:.14g} cf={cf:.14g} ci={ci:.14g} db={a.gain} fu={a.unity}Meg\n'
    return net+template[template.index('Erate rate'):]


def main(speeds=(50,100,200,1000,5000)):
    exe=Path(os.environ.get('LTSPICE_EXE',Path(os.environ.get('LOCALAPPDATA','.'))/
                            'Programs/ADI/LTspice/LTspice.exe'))
    RUNS.mkdir(exist_ok=True)
    k=compile_kernel()
    with (HERE/'designs.csv').open() as f:
        rows=[r for r in csv.DictReader(f) if r['goal']=='balanced']
    report=[]
    if (HERE/'spice_check.csv').exists():
        with (HERE/'spice_check.csv').open() as f:
            report=[r for r in csv.DictReader(f) if int(r['S']) not in speeds]
    for row in rows:
        s,p,lead,_=build(row)
        if s not in speeds:
            continue
        for case in ('compensated','no_lead'):
            used=lead if case=='compensated' else np.zeros(2)+1e-18
            text=deck(s,p,used)
            if case=='compensated':
                (HERE/f'candidate_{s}.cir').write_text(text,encoding='ascii')
            path=RUNS/f'optimized_{s}_{case}.cir'
            path.write_text(text,encoding='ascii')
            a=batch(exe,path,102/s)
            r=Circuit(k,s,seconds=102,parts=p,lead=used,hz=8000).run()
            t=a['time']*s
            edges=np.flatnonzero(np.diff(np.rint(a['switched'])))+1
            assert len(edges)>=460
            np.testing.assert_array_equal(np.rint(a['switched'][edges[:460]]),r.events[:460,1])
            err=(t[edges[:460]]-r.events[:460,0])*1000
            y=np.interp(np.arange(20001)/200,t,a['attitude'])
            stats=dict(S=s,case=case,max_edge_ms=max(abs(err)),last_open_diff_ms=err[458],
                       angle_diff_deg=np.sqrt(np.mean((y-r.trajectory[:20001,0])**2))*DEG,
                       spice_last_s=t[edges[458]],kernel_last_s=r.events[458,0])
            print(stats,flush=True)
            report.append(stats)
            save(HERE/'spice_check.csv',report)
            assert stats['max_edge_ms']<1.0


if __name__=='__main__':
    main()
