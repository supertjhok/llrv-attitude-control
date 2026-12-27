"""Run the LTspice decks and compare independently generated samples."""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys

import numpy as np
from scipy.integrate import solve_ivp

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from llrv import Parameters, simulate

RUNS = HERE / 'runs'
CASES = {
    # P13 and P4 of Computer 2, respectively
    'matched': (0.25, 1.8 / np.pi),
    'drawing': (0.25, 0.573),
    'settings': (0.265, 0.577),
}
DURATION = {'pilot': 100, 'rate': 10, 'pulse': 4, 'bell': 6}


def raw(path):
    """Only uncompressed double-precision LTspice transient output."""
    header, data = path.read_bytes().split('Binary:\n'.encode('utf-16le'), 1)
    header = header.decode('utf-16le')
    if not all(k in header for k in ['Transient Analysis', 'real double', 'nocompression']):
        raise ValueError('Expected double transient output with compression disabled')
    cols = [line.split()[1].lower() for line in header.split('Variables:\n')[1].splitlines()]
    n = int(re.search(r'No. Points:\s+(\d+)', header)[1])
    a = np.frombuffer(data, '<f8').reshape(n, len(cols))
    if not np.isfinite(a).all() or np.any(np.diff(a[:, 0]) < 0):
        raise ValueError(f'Invalid trace in {path}')
    return {key.removeprefix('v(').removesuffix(')'): v for key, v in zip(cols, a.T)}


def run(exe, kind, key, step_us=500):
    source = 'pilot' if kind == 'rate' else kind
    deck = (HERE / (source + '.cir')).read_text()
    p13, p4 = CASES[key]
    for param, val in [('P13', p13), ('P4', p4)]:
        deck, count = re.subn(rf'\b{param}=[0-9.]+', f'{param}={val:.15g}', deck)
        assert count == 1
    if kind == 'rate':
        deck = deck.replace('mode=1', 'mode=0').replace('.tran 0 100 ', '.tran 0 10 ')
    deck = re.sub(r' [0-9]+u uic', f' {step_us}u uic', deck)
    filename = RUNS / f'{kind}_{key}_{step_us}.cir'
    filename.write_text(deck, encoding='ascii')
    return batch(exe, filename, DURATION[kind])


def batch(exe, filename, stop):
    out = filename.with_suffix('.raw')
    # LTspice 26.0.1 intermittently exits with a Windows heap/access fault
    # on this host. Discard the partial raw file. Retry once for these faults only.
    for attempt in range(2):
        out.unlink(missing_ok=True)
        proc = subprocess.run([str(exe), '-b', filename.name], cwd=RUNS,
                              creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0), timeout=150)
        if not proc.returncode:
            break
        if attempt or proc.returncode not in (0xC0000374, 0xC0000005):
            proc.check_returncode()
        print(f'LTspice {proc.returncode:#x} on {filename.name}, retrying once', file=sys.stderr)
    if not out.exists():
        raise RuntimeError(filename.with_suffix('.log').read_text(errors='replace')[-900:])
    values = raw(out)
    log = filename.with_suffix('.log').read_text(errors='replace')
    if 'WARNING:' in log.upper() or 'Total elapsed time' not in log:
        raise RuntimeError(log[-1200:])
    if abs(values['time'][-1] - stop) > 1e-8:
        raise RuntimeError(f'Incomplete run: {filename}')
    return values


def sample(a, key, t):
    return np.interp(t, a['time'], a[key])


def six_axis(t, exact=False):
    """Independent IV-3 integration in radians, feet and seconds, using commanded moments."""
    def doublet(t, a, b, c):
        return np.interp(t, [a, a+.001, b, b+.001, c, c+.001], [0, 1, 1, -1, -1, 0])
    def rhs(t, y):
        p, q, r, phi, theta, psi, vx, vy, vz = y[:9]
        cp, ct, cs = np.cos([phi, theta, psi])
        sp, st, ss = np.sin([phi, theta, psi])
        yaw = (r*cp + q*sp)/ct
        # IV-39 approximates sin(theta) with a potentiometer tap.
        factor = 1 if exact else .573 * np.pi/1.8
        roll = p + yaw*(st if exact else .035*theta*90/np.pi)
        return [.25*doublet(t, 1, 1.5, 2), .25*doublet(t, 1.2, 2, 2.8),
                -.25*doublet(t, 1.4, 2, 2.6), factor*roll, factor*(q*cp-r*sp), factor*yaw,
                -500/93*(cs*cp*st + ss*sp), -500/93*(ss*cp*st - cs*sp),
                500/93*(1-cp*ct), vx, vy, vz]
    sol = solve_ivp(rhs, [0, t[-1]], np.zeros(12), t_eval=t, rtol=1e-10,
                    atol=1e-12, max_step=.003, method='DOP853')
    assert sol.success
    return sol.y


def peak(x):
    return float(np.max(np.abs(x)))


def rms(x):
    return float(np.sqrt(np.mean(x*x)))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--exe', default=os.environ.get('LTSPICE_EXE',
        Path(os.environ.get('LOCALAPPDATA', '.')) / 'Programs/ADI/LTspice/LTspice.exe'))
    args = parser.parse_args()
    exe = Path(args.exe).resolve()
    if not exe.is_file():
        parser.error('Specify --exe with the path to LTspice.exe')
    RUNS.mkdir(exist_ok=True)
    for lib in ['reac.lib', 'mit.lib', 'reac_amp.asy', 'mit_control.asy', 'pitch.asc']:
        shutil.copyfile(HERE/lib, RUNS/lib)
    metrics = {}
    traces = {}
    asc = batch(exe, RUNS/'pitch.asc', 4)
    metrics['pitch_asc'] = dict(a5_V=float(asc['a5'][-1]), trk106_V=float(asc['trk106'][-1]))
    assert abs(asc['a5'][-1]-12.5) < 2e-5 and abs(asc['trk106'][-1]-17.9062464) < 6e-5
    for key in ['drawing', 'settings']:
        a = run(exe, 'pulse', key)
        # Integral of the one-second trapezoid. A5 = 50 q, Trk106 = theta_deg/2.
        p13, p4 = CASES[key]
        expected = 50*p13
        predicted = expected*p4*(4-1.5000005)
        metrics['pulse_'+key] = dict(a5_V=float(a['a5'][-1]), trk106_V=float(a['trk106'][-1]),
                                    expected_a5=expected, expected_trk106=predicted)
        assert abs(a['a5'][-1]-expected) < 2e-5 and abs(a['trk106'][-1]-predicted) < 6e-5
    b = run(exe, 'bell', 'drawing', 50)
    t = np.linspace(0, 6, 6001)
    labels = 'p50 q50 r50 phi2 theta2 psi2 nvx nvy nvz x10 y10 z20'.split()
    scale = [1/50]*3 + [np.pi/90]*3 + [-1]*3 + [10, 10, 20]
    actual = np.array([sample(b, name, t)*s for name, s in zip(labels, scale)])
    ideal, patch = six_axis(t, True), six_axis(t)
    def errors(diff):
        return dict(zip(('rate_rad_s', 'angle_rad', 'velocity_ft_s', 'position_ft'),
                        [peak(group) for group in np.split(diff, 4)]))
    metrics['six_dof'] = dict(vs_patch=errors(actual-patch), vs_IV3=errors(actual-ideal),
                              final_ft=actual[-3:, -1].tolist())
    np.savetxt(RUNS/'six_axis.csv', np.column_stack([t, actual.T, patch.T, ideal.T]),
               delimiter=',', comments='', header='time_s,'+','.join(
                   f'{k}_{x}' for k in ('lt', 'patch', 'iv3')
                   for x in 'p q r phi theta psi vx vy vz x y z'.split()))
    assert peak(actual-patch) < 5e-5
    assert peak(actual-ideal) < .002
    for mode in ('rate', 'pilot'):
        ref = np.array([(s.time_s, s.attitude, s.rate) for s in simulate(
            Parameters(pilot=mode=='pilot'), duration=DURATION[mode])])
        t = ref[:, 0]
        traces[mode] = {'time': t, 'python': ref[:, 1 if mode == 'pilot' else 2]}
        columns = [t, ref[:,1], ref[:,2]]
        header = ['time_s', 'python_attitude', 'python_rate']
        for key, step in [('matched',500), ('matched',250), ('drawing',500), ('settings',500)]:
            v = run(exe, mode, key, step)
            tag = key if step == 500 else 'refined'
            theta, q = [sample(v, k, t) for k in ['attitude', 'rate']]
            signal = theta if mode == 'pilot' else q
            traces[mode][tag] = signal
            diff = signal - traces[mode]['python']
            tail = signal[t >= DURATION[mode]/2]
            metrics[mode+'_'+tag] = dict(max_abs=peak(diff), rms=rms(diff),
                final=float(signal[-1]), tail_min=float(tail.min()), tail_max=float(tail.max()),
                angle_max_error=peak(theta-ref[:,1]), rate_max_error=peak(q-ref[:,2]))
            columns.extend([theta, q])
            header.extend([tag+'_attitude', tag+'_rate'])
        # Netlist and run the editable sheet as a separate regression test.
        sheet = (HERE/'closed_loop.asc').read_text()
        if mode == 'rate':
            sheet = sheet.replace('mode=1', 'mode=0')
        filename = RUNS / (mode + '_sheet.asc')
        filename.write_text(sheet, encoding='ascii')
        v = batch(exe, filename, DURATION[mode])
        quantity = 'attitude' if mode == 'pilot' else 'rate'
        err = sample(v, quantity, t) - traces[mode]['python']
        metrics[mode+'_asc'] = dict(max_abs=peak(err), rms=rms(err))
        assert peak(err) < (.0005 if mode == 'pilot' else .00001)
        np.savetxt(RUNS/(mode+'.csv'), np.column_stack(columns), delimiter=',',
                   fmt='%.10g', header=','.join(header), comments='')
    for key in ('matched', 'refined'):
        assert metrics['rate_'+key]['max_abs'] < 1e-5
        assert metrics['pilot_'+key]['max_abs'] < .0005
    report = json.dumps(metrics, indent=2)
    (HERE/'results.json').write_text(report+'\n')
    print(report)
    from plot import compare
    compare(traces, actual, ideal, HERE)



if __name__ == '__main__':
    main()
