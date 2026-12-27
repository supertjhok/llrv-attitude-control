"""Independent nominal check against LTspice including the transport delays."""
from loop import HERE, Circuit, compile_kernel
from compare_spice import batch, RUNS
from performance import PARTS
import os
import numpy as np
from pathlib import Path


def main():
    exe = Path(os.environ.get('LTSPICE_EXE',
               Path(os.environ.get('LOCALAPPDATA','.'))/'Programs/ADI/LTspice/LTspice.exe'))
    kernel = compile_kernel()
    RUNS.mkdir(exist_ok=True)
    for s, c, name, rf in [(20,1000,'OPA189',20000),(200,100,'OPA189',20000),
                           (200,100,'OPA828',20000),(1000,10,'OPA828',20000),
                           (20,1000,'OPA189',4990),(200,100,'OPA828',4990),
                           (1000,10,'OPA828',4990)]:
        amp = PARTS[name]
        deck = (HERE/'pilot_hardware.cir').read_text().replace('S=200 Cint=100n',f'S={s} Cint={c}n')
        deck = deck.replace('=170',f'={amp.gain}').replace('=8Meg',f'={amp.unity}Meg')
        deck = deck.replace('Rsum=20k',f'Rsum={rf}')
        path = RUNS/f'pilot_{s}_{name}_{rf}.cir'
        path.write_text(deck, encoding='ascii')
        a = batch(exe,path,102/s)
        t = a['time']*s
        trace = Circuit(kernel,s,c*1e-9,name,name,seconds=102,feedback=rf).run()
        ident = np.flatnonzero(np.diff(np.rint(a['switched'])))+1
        events = trace.events
        n = min(len(ident),len(events))
        assert n >= 460
        np.testing.assert_array_equal(np.rint(a['switched'][ident[:n]]), events[:n,1])
        err = (t[ident[:n]]-events[:n,0])*1000
        x = np.interp(np.arange(20001)/200,t,a['attitude'])
        rms = np.mean((x-trace.trajectory[:20001,0])**2)**.5
        print(s,name,rf,n,'edges, max timing delta (ms)',max(abs(err)),'attitude RMS',rms,flush=True)
        assert np.max(abs(err))<2 and rms<.0003


if __name__=='__main__':
    main()
