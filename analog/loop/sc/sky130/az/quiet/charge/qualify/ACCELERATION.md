# Opt-in sampled PNoise acceleration

The local ngspice checkout on `ltspice-extensions` contains standalone commit `3af3d5664` on top of `b077f4ff69a71b772476c69969a4d4ff89f92290`. The build used here is independent of the diagnostic executable used for [circuit qualification](README.md).

## Usage and scope

Put these commands in the control block before running a sampled PNoise analysis.

```spice
set pnoise_separable
set rf_profile
run
```

Check for `separable=1`. Use `unset pnoise_separable` to obtain the direct reference. The option remains off by default for sampled sweeps. Use the path printed by the build script for `FAST_NGSPICE`.

The [sweep implementation](https://github.com/mandalsoumyajit/ngspice/blob/3af3d5664575fad097c69776dee6f909b49ff16f/src/spicelib/analysis/dcpss.c#L2114) reuses the existing source-law detector and folding engine. For a separable density A(t)/|f|^EF, the frequency scale can be applied to Fourier coefficients after accumulating phase-dependent amplitudes. The method still reloads the bias at every phase and retains the direct white-noise mean. One law vector covers the sweep. The ordinary exit path frees it. The sampled path checks workspace for three added doubles per generator. Unsupported devices, invalid source laws, correlated BSIM4v7 gate noise and insufficient workspace leave direct evaluation in place. The folding routine also handles extreme ratios by reverting to direct evaluation at that offset. Oscillator phase and linewidth calls pass a null law vector. No LLRV environment variable, probe or binary export was added to the fork.

## Measured comparison

[Driver](speed.py) · [Output vectors and timings](speed.csv)

| Actual MIM deck | Phases | Sidebands | Direct | Separable | Speedup |
|---|---:|---:|---:|---:|---:|
| One stage | 1,024 | 13 | 6.59 s | 3.44 s | 1.91× |
| One stage | 1,024 | 53 | 22.15 s | 8.36 s | 2.65× |
| Coupled stages, two apertures | 1,280 | 7 | 20.32 s | 11.85 s | 1.71× |

Each timing covers one process including startup and file handling. These are indicative single runs on a shared machine. At 1.96, 98,000.98 and 196,000 Hz the 12 output PSD and accumulated RMS pairs agreed to the saved precision, checked with relative tolerance 10⁻⁹ and zero absolute tolerance. The coarse three-frequency sweep tests equivalence only. The single-cell low-offset PSD still changes from 2.23 × 10⁻¹¹ to 3.59 × 10⁻¹¹ V²/Hz between the two orders. Check convergence independently. The coupled noise estimates use the time-domain solver.

## Regression results

* [PSS stability and sampled cases](https://github.com/mandalsoumyajit/ngspice/blob/3af3d5664575fad097c69776dee6f909b49ff16f/tests/pss_stability.py) passed all 55 tests with KLU and 53 with sparse, with two KLU-only skips. New checks compare five offsets and multiple apertures for white and flicker sources. They exercise zero workspace and unsupported diode and BSIM4v7 tnoiMod 2 callbacks.
* [RF sweep tests](https://github.com/mandalsoumyajit/ngspice/blob/3af3d5664575fad097c69776dee6f909b49ff16f/tests/parallel_rf.py) passed for sparse and KLU with the serial build, including the sampled eligibility flag, time-average paths and ordering.
* The [SKY130 event comparisons](https://github.com/mandalsoumyajit/ngspice/blob/3af3d5664575fad097c69776dee6f909b49ff16f/tests/compare_events.py) passed against the fork's saved reference in both modes. The largest RMS discrepancy was 0.705%, the largest amplitude spectral density discrepancy 1.344% and the maximum phase-noise error 0.0051 dB. No external simulator was invoked.
* This build uses KLU support with OpenMP disabled. Multithreaded builds, sanitizer runs and repeated shared-library lifetimes remain untested. The sampled loop is serial. I recommend retaining explicit opt-in for review.

## Local reproduction

Run `bash build_fast.sh` to build an isolated copy from the pinned acceleration commit. Use the printed directory to locate `install/bin/ngspice`. Then run `bash local.sh fork /absolute/path/to/install/bin/ngspice` to run the [current working-tree regressions](fork_tests.sh) and balanced comparison. The fork's SKY130 event fixtures use the local release 0.1.0 tree. The balanced benchmark uses the installed Ciel PDK. The pinned diagnostic build and the regular ngspice installation remain unchanged.
