"""Finite-time error budget for a modern four-amplifier Bell IV-39 pitch patch."""
from scipy.integrate import trapezoid
from dataclasses import dataclass
import argparse
import csv
from pathlib import Path
from itertools import product

import numpy as np
from scipy.linalg import expm

HERE = Path(__file__).resolve().parent
KT = 1.380649e-23 * 298.15
RF, CF, CIN = 20e3, 10e-12, 15e-12
DURATION, EDGE, DRIVE, LIMIT = 4., .001, 4., 10.
IDEAL = DRIVE * .5 * 2.5 * .573 * (DURATION - 1.5)
SCALES = [m*10.**k for k in range(-1, 5) for m in (1, 2, 5)] + [100000.]
CAPS = [m*10.**k for k in range(-10, -6) for m in (1, 2.2, 4.7)] + [1.e-6]


@dataclass(frozen=True)
class Amp:
    # dB, MHz (unity), V/us, nV/rtHz, fA/rtHz, nVrms, uV and pA (max @25 C)
    gain: float
    unity: float
    slew: float
    en: float
    inoise: float
    lf: float
    vos: float
    ib: float


PARTS = {'OPA140': Amp(126, 11, 20, 5.1, .8, 42, 120, 10),
         'OPA189': Amp(170, 8, 20, 5.2, 165, 17, 3, 300),
         'OPA828': Amp(130, 45, 150, 4, 1.2, 60, 125, 5)}


def stages(speed, cap, summer, integrator, leakage):
    return [(PARTS[summer], 2*RF, RF, CF),
            (PARTS[integrator], .4/(cap*speed), leakage/cap, cap),
            (PARTS[summer], RF, RF, CF),
            (PARTS[integrator], 1/(.573*cap*speed), leakage/cap, cap)]


def system(parts, bandwidth, lead=(0.,0.)):
    # Per stage z=out-Vminus/h and y=Vminus/h. Output is z+y.
    # Keep slow capacitor charge separate from the fast amplifier state.
    a, b = np.zeros((9, 9)), np.zeros((9, 9))
    white, lf, dc, reset = np.zeros((3, 9)), np.zeros(4), np.zeros(9), np.zeros(9)
    for j, (amp, ri, rf, cf) in enumerate(parts):
        z, y = 2*j, 2*j+1
        # Optional feedforward C across Ri on A10/A15 only. For these stages
        # z=out-Vminus/h+(Ci/Cf)*previous and Vminus=h*y+(Ci/Ct)*previous.
        ci = lead[j//2] if j%2==0 else 0.
        ct = cf + CIN + ci
        h, w = cf/ct, 2*np.pi*amp.unity*1e6
        a[z, z] = -1/(rf*cf)
        a[z, y] = (h/ri - (1-h)/rf)/cf
        if j:
            a[z, z-2:z] = -1/(ri*cf)
        else:
            b[z, -1] = -1/(ri*cf)
        b[z, z] = 1/cf
        a[y] = -a[z]
        b[y] = -b[z]
        a[y, z:y+1] -= w*10**(-amp.gain/20)
        a[y, y] -= w*h
        b[y, y] = w
        if ci:
            g=(ci/ct)*(1/ri+1/rf)/cf
            if j:
                a[z,z-2:z]+=g
                a[y,z-2:z]-=g+w*ci/ct
            else:
                b[z,-1]+=g
                b[y,-1]-=g+w*ci/ct
        white[:, z] = [4*KT*(1/ri+1/rf), (amp.inoise*1e-15)**2, 0]
        white[2, y] = (amp.en*1e-9)**2
        lf[j] = max(0, (amp.lf*1e-9)**2 - 9.9*white[2, y])/np.log(100)
        dc[z:y+1] = [amp.ib*1e-12, amp.vos*1e-6]
        if j in (1, 3):
            reset[z] = KT/cf
    a[-1, -3:] = 2*np.pi*bandwidth*np.array([1, 1, -1])
    return a, b, white, lf, dc, reset


def transition(a, t):
    # Small norm seed avoids exponentiating unstable Van Loan block at full T.
    k = max(0, int(np.ceil(np.log2(2*t*np.linalg.norm(a, np.inf)))))
    return k, t/2**k


def increment(m):
    """exp(m)-I at small norm. Retain sub-ulp leakage per short step."""
    term = result = m
    for k in range(2, 18):
        term = term @ m / k
        result = result + term
    return result


def covariance(a, b, white, t):
    """Finite-horizon state covariance per independent one-sided white PSD group."""
    k, dt = transition(a, t)
    q = (b*white[:, None, :]) @ b.T / 2
    n = len(a)
    delta = increment(a*dt)
    f = np.eye(n) + delta
    p = np.array([expm(np.block([[a, qi], [a*0, -a.T]])*dt)[:n, n:] @ f.T for qi in q])
    for _ in range(k):
        p += f @ p @ f.T
        delta = 2*delta + delta @ delta
        f = np.eye(n) + delta
    return f, p


def flicker(a, b, f, lf, t, points=800):
    # Fourier response from reset to one sample. Integrate a/f in log frequency.
    freq = np.geomspace(.01, 1e8, points)
    jw = 2j*np.pi*freq
    rhs = np.eye(len(a))[-1] - np.exp(-jw[:, None]*t)*f[-1]
    h = np.linalg.solve(jw[:, None, None]*np.eye(len(a))-a.T, rhs[..., None])
    resp = h[..., 0] @ b[:, 1:8:2]
    return trapezoid(np.abs(resp)**2 @ lf, np.log(freq))


def solve_pulse(a, b, speed, t):
    # Augment by input and slope for an exact linear ramp, plus 8 DC error columns.
    mat = np.zeros((19, 19))
    mat[:9, :9], mat[:9, 9:18], mat[17, 18] = a, b, 1
    state = np.zeros(19)
    # Zero initial conditions, including DC error channels.
    edges = np.array([0, 1-EDGE/2, 1+EDGE/2, 2-EDGE/2, 2+EDGE/2])/speed
    values = [0, 0, DRIVE, DRIVE, 0, 0]
    total = np.eye(19)
    for i, dt in enumerate(np.diff(np.r_[edges, t])):
        state[17:] = values[i], (values[i+1]-values[i])/dt
        k, seed = transition(a, dt)
        delta = increment(mat*seed)
        for _ in range(k):
            delta = 2*delta + delta @ delta
        step = np.eye(19) + delta
        total = step @ total
        state = step @ state
    return state[8], total[8, 9:17]


def evaluate(speed, cap, summer, integrator, ppm=25., leakage=10000., bw=100., points=800):
    parts = stages(speed, cap, summer, integrator, leakage)
    bandwidth = speed*bw
    t = DURATION/speed + 1/(2*np.pi*bandwidth)
    a, b, white, lf, dc, reset = system(parts, bandwidth)
    f, cov = covariance(a, b, white, t)
    flick = flicker(a, b, f, lf, t, points)
    ktc = f[-1]**2 @ reset
    variance = cov[:, -1, -1].sum() + flick + ktc
    sigma = np.sqrt(variance)
    out, sensitivity = solve_pulse(a, b, speed, t)
    ib, vos = (np.abs(sensitivity)*dc[:8]).reshape(4, 2).sum(axis=0)
    # Peak and slope bounds for a unit input. Reserve 2x slew margin.
    peaks = np.array([.5, 1.25, 1.25, (t*speed-1.5)*1.25*.573])
    slopes = np.array([.5/EDGE, 1.25, 1.25, 1.25*.573])*speed
    sr = np.array([p[0].slew*1e6 for p in parts])
    vmax = min(LIMIT, min(LIMIT/peaks), min(.5*sr/slopes))
    high = vmax*abs(out)/DRIVE
    gain = IDEAL*((1+ppm*1e-6)**4-1)
    dynamic = abs(out-IDEAL)
    err = dynamic + gain + ib + vos + 3*sigma
    zeroed = dynamic + gain + 3*np.sqrt(2)*sigma
    return dict(speed=speed, solve_s=DURATION/speed, sample_s=t, paired_s=2*t, summer=summer,
        integrator=integrator, C_nF=cap*1e9, R5_ohm=parts[1][1], R1_ohm=parts[3][1],
        bw_Hz=bandwidth, tauL_s=leakage, gain_ppm=ppm,
        output_V=out, variance_V2=variance, rms_uV=sigma*1e6,
        angle_variance_deg2=variance/.2**2, angle_rms_deg=sigma/.2,
        resistor_uV=np.sqrt(cov[0,-1,-1])*1e6, current_uV=np.sqrt(cov[1,-1,-1])*1e6,
        voltage_uV=np.sqrt(cov[2,-1,-1])*1e6, flicker_uV=np.sqrt(flick)*1e6,
        reset_uV=np.sqrt(ktc)*1e6, max_input_V=vmax, max_output_V=high,
        input_floor_V=3*sigma*DRIVE/abs(out), range_dB=20*np.log10(high/(3*sigma)),
        noise_bits=np.log2(high/(3*sigma)), dc_range_dB=20*np.log10(high/(ib+vos+3*sigma)),
        dynamic_uV=dynamic*1e6, bias_uV=ib*1e6,
        offset_uV=vos*1e6, trim_uV=gain*1e6, error_uV=err*1e6,
        bits=np.log2(IDEAL/err), zeroed_bits=np.log2(IDEAL/zeroed), passes=vmax>=DRIVE)

def sweep(scales=SCALES, **kw):
    for s, c, summer, integrator in product(scales, CAPS, PARTS, PARTS):
        if 19999.99 <= .4/(c*s) <= 4.001e6:
            yield evaluate(s, c, summer, integrator, **kw)


def best(rows, metric):
    return [max((r for r in rows if r['speed']==s and r['passes']),
                key=lambda r: r[metric]) for s in sorted(set(r['speed'] for r in rows if r['passes']))]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--ppm', type=float, default=25, help='residual gain error per stage')
    parser.add_argument('--bw', type=float, default=100, help='readout Hz per unit speed')
    parser.add_argument('--leakage', type=float, default=10000, help='insulation time constant (s)')
    parser.add_argument('--bits', type=float, default=12, help='accuracy goal')
    parser.add_argument('--scales', type=float, nargs='+', default=SCALES,
                        help='model seconds per bench second, e.g. 10 20 100 200')
    parser.add_argument('--overhead-ms', type=float, default=0, help='reset and acquisition per run')
    parser.add_argument('--folder', type=Path, default=HERE)
    args = parser.parse_args()
    if min(args.bw, args.leakage) <= 0 or args.ppm < 0:
        parser.error('Positive bandwidth and insulation time and nonnegative ppm required')
    folder = args.folder
    folder.mkdir(parents=True, exist_ok=True)
    if args.overhead_ms < 0 or not all(.1 <= s <= 1e5 for s in args.scales):
        parser.error('Use nonnegative overhead and scale factors from 0.1 to 100000')
    rows = list(sweep(scales=sorted(set(args.scales)), ppm=args.ppm, leakage=args.leakage, bw=args.bw))
    for row in rows:
        row['cycle_s'] = row['sample_s'] + .001*args.overhead_ms
        row['pair_cycle_s'] = 2*row['cycle_s']
    top, paired = best(rows, 'bits'), best(rows, 'zeroed_bits')
    for name, data in [('candidates',rows), ('single',top), ('paired',paired),
                       ('quietest',best(rows,'noise_bits'))]:
        with (folder/(name+'.csv')).open('w',newline='') as file:
            writer = csv.DictWriter(file, fieldnames=data[0].keys())
            writer.writeheader()
            writer.writerows(data)
    print(len(rows),'candidates')
    if not top:
        print('No feasible design at these speeds. See candidates.csv.')
        return
    for r, p in zip(top, paired):
        print('{speed:8g}x {summer}/{integrator} {C_nF:6g} nF {rms_uV:8.3f} uV '
              '{range_dB:6.1f} dB {dynamic_uV:7.1f} uV dyn {bits:5.2f} bits'.format(**r),
              ' paired {summer}/{integrator} {zeroed_bits:5.2f}'.format(**p))
    for name, data, metric, count in [('single',top,'bits',1), ('paired',paired,'zeroed_bits',2)]:
        ok = [r for r in data if r[metric] >= args.bits]
        print(name, 'fastest passing (speed, seconds):',
              (ok[-1]['speed'], count*ok[-1]['cycle_s']) if ok else 'none')
    from budget_plot import draw
    draw(top, paired, folder, args)


if __name__ == '__main__':
    main()
