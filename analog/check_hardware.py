"""Cross-check performance.py against a physical RC netlist at several speeds."""
import os
from pathlib import Path
import numpy as np
from compare_spice import RUNS, batch
from performance import HERE, PARTS, evaluate


def main():
    exe = Path(os.environ.get('LTSPICE_EXE',
             Path(os.environ.get('LOCALAPPDATA','.'))/'Programs/ADI/LTspice/LTspice.exe'))
    RUNS.mkdir(exist_ok=True)
    for s, c, summ, integ in [(1,1000,'OPA189','OPA140'),(20,1000,'OPA189','OPA189'),
                              (200,100,'OPA189','OPA189'),(325,47,'OPA189','OPA189'),
                              (500,22,'OPA828','OPA828'),(750,22,'OPA828','OPA828'),
                              (10000,1,'OPA828','OPA828')]:
        r = evaluate(s,c*1e-9,summ,integ)
        deck = (HERE/'hardware.cir').read_text().replace('S=200 Cint=100n',f'S={s} Cint={c}n')
        for name, amp in [('Sum',PARTS[summ]), ('Int',PARTS[integ])]:
            deck = deck.replace('a'+name+'=170', f'a{name}={amp.gain}')
            deck = deck.replace('f'+name+'=8Meg', f'f{name}={amp.unity}Meg')
        file = RUNS/f'hardware_{s}.cir'
        file.write_text(deck, encoding='ascii')
        trace = batch(exe, file, r['sample_s'])
        diff = trace['sample'][-1]-r['output_V']
        peaks = [np.max(abs(trace[k])) for k in ('a10','a5','a15','a1')]
        print(f"{s:6g}x   SPICE {trace['sample'][-1]:.9f} V   delta {diff*1e6:.3f} uV   "
              f"peak {max(peaks):.5f} V")
        assert abs(diff) < 2e-6 and max(peaks) < 10


if __name__ == '__main__':
    main()
