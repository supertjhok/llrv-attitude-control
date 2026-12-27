"""Stochastic, closed-loop Bell pitch simulation. See README.md for conventions."""
import ctypes as ct
from dataclasses import dataclass
from pathlib import Path
import os
import shutil
import subprocess
import sys

import numpy as np
from scipy.fft import irfft

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from performance import stages, system, covariance, transition, increment

# Angular position in volts per normalized MIT unit. 0.2 V/degree x 0.1 rad.
P4 = 1.8/np.pi
SCALE = np.array([1., .5, 1., 1/(2*P4)])
ROOT = HERE/'build'


def compile_kernel(tangent=False, delayed=False, forced=False):
    windows = os.name=='nt'
    ROOT.mkdir(exist_ok=True)
    path = ROOT/('pilot.dll' if windows else 'pilot.so')
    src = HERE/'pilot.cpp'
    if not path.exists() or path.stat().st_mtime < src.stat().st_mtime:
        compiler = os.environ.get('CXX') or shutil.which('g++') or 'C:/msys64/mingw64/bin/g++.exe'
        args = ['-static'] if windows else ['-fPIC']
        env = dict(os.environ)
        env['PATH'] = str(Path(compiler).parent)+os.pathsep+env['PATH']
        subprocess.run([compiler,'-std=c++17','-O3','-shared',*args,str(src),'-o',str(path)],
                       check=True, env=env)
    lib = ct.CDLL(str(path))
    run = lib.delayed_loop if delayed else (lib.differentiate_loop if tangent else lib.simulate_loop)
    if forced:
        if tangent or delayed:
            raise ValueError('Forced kernel uses per-step increments only')
        run = lib.forced_loop
    run.argtypes = 5*[ct.c_int] + 9*[np.ctypeslib.ndpointer(np.float64, flags='C_CONTIGUOUS')]
    run.restype = ct.c_int
    return run


@dataclass
class Run:
    trajectory: np.ndarray
    events: np.ndarray
    peaks: np.ndarray


def response(a, u, dt):
    # Integrated unit step response evaluated at 513 fractions of one time step.
    m = np.zeros((10,10))
    m[:9,:9], m[:9,9] = a, u
    k,t = transition(a,dt/512)
    d = increment(m*t)
    for _ in range(k):
        d = 2*d+d@d
    pulse = np.zeros((513,9))
    for i in range(512):
        pulse[i+1] = pulse[i]+d[:9,:9]@pulse[i]+d[:9,9]
    return pulse


def flicker(rng, n, speed, coeff):
    # Independent log-band spectral amplitudes in 5 ms model-time blocks.
    # Frequencies below 1/T are represented by a common level within each run.
    fs = 200*speed
    df = fs/n
    freq = np.arange(1,n//2+1)*df
    bands = np.maximum(0, np.log(np.minimum(freq+df/2,1e8)/np.maximum(freq-df/2,.01)))
    z = rng.standard_normal((2,len(freq),4))
    spectrum = np.zeros((len(freq)+1,4),complex)
    spectrum[1:] = (z[0]+1j*z[1])*(n/2)*np.sqrt(bands[:,None]*coeff)
    if n%2==0:
        spectrum[-1] *= 2
    spectrum[0] = rng.standard_normal(4)*n*np.sqrt(coeff*max(0,np.log(.5*df/.01)))
    return irfft(spectrum,n=n,axis=0)


class Circuit:
    def __init__(self, kernel, speed=1, cap=1e-6, summer=None, integrator=None,
                 hz=2000, seconds=100, leakage=10000, feedback=20000., parts=None, lead=(0.,0.)):
        if hz%200 or hz<1000 or not isinstance(seconds,int) or seconds<2 or speed<=0:
            raise ValueError('Choose integer seconds >=2 and a multiple of 200 Hz >=1000.')
        self.kernel, self.hz, self.seconds, self.speed = kernel, hz, seconds, speed
        self.parts = None
        a, b, white = np.zeros((9,9)), np.zeros((9,9)), np.zeros((3,9))
        self.dc = self.reset = np.zeros(9)
        self.lf = np.zeros(4)
        dt = 1/(speed*hz)
        self.lead=lead
        if summer is None and parts is None:
            # Exact normalized MIT plant in the same state slots.
            a[2,8], a[6,2] = 2*speed, P4*speed
        else:
            if parts is None:
                parts = stages(speed,cap,summer,integrator,leakage)
                for j in (0,2):
                    amp, ri, rf, cf = parts[j]
                    parts[j] = (amp,feedback*ri/rf,feedback,cf)
                amp, _, rf, c = parts[3]
                parts[3] = (amp,1/(P4*speed*c),rf,c)
            self.parts = parts
            a,b,white,self.lf,self.dc,self.reset = system(self.parts,1.,lead)
            # Remove output readout. Close the loop through raw A5 and A1.
            a[-1] = 0
            a[:8,8] = 1.6*b[:8,8]  # 200 lb-ft, using 4 V per 500 lb-ft
            b[:,8] = 0
        u = np.zeros(9)
        a[8,8],u[8] = -speed/.05,speed/.05
        f,cov = covariance(a,b,white,dt)
        self.F = np.ascontiguousarray(f)
        self.pulse = response(a,u,dt)
        self.L = np.zeros((8,8))
        if self.parts is not None:
            q = cov.sum(axis=0)[:8,:8]
            self.L = np.linalg.cholesky((q+q.T)/2)
        self.dcmap = np.array([response(a,v,dt)[-1] for v in b[:,:8].T])

    def run(self, seed=0, mode='nominal', ppm=25., stride=None):
        if mode not in ('nominal','noise','spread','both') or (mode!='nominal' and seed<=0):
            raise ValueError('Select a mode and a positive seed for random runs')
        hz, seconds = self.hz, self.seconds
        if stride is None:
            stride = hz//200
        if stride<1 or hz*seconds%stride:
            raise ValueError('Stride must divide the trajectory')
        size = seconds*200
        rng, thermal = np.random.default_rng(seed), mode in ('noise','both')
        gains, offset = SCALE.copy(), np.zeros(9)
        force, initial = np.zeros((size,9)), np.zeros(9)
        if mode in ('spread','both'):
            offset = rng.uniform(-1,1,9)*self.dc
            gains *= np.cumprod(1+rng.uniform(-ppm,ppm,4)*1e-6)
        force[:] = offset[:8] @ self.dcmap
        if thermal:
            initial = rng.standard_normal(9)*np.sqrt(self.reset)
            force += flicker(rng,size,self.speed,self.lf) @ self.dcmap[1::2]
        out = np.empty((hz*seconds//stride+1,3))
        edges,peaks = np.empty((seconds*50,2)),np.zeros(4)
        n = self.kernel(hz*seconds,hz,stride,seed if thermal else 0,len(edges),
                        self.F,self.pulse,self.L,initial,force,gains,out,edges,peaks)
        if n<0 or not np.isfinite(out).all():
            raise RuntimeError('Edge overflow or nonfinite trajectory')
        return Run(out,edges[:n].copy(),peaks)
