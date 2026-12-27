# ngspice decision for the 400 kHz study

**Follow-up.** The [sampled acceleration](qualify/ACCELERATION.md) has since been implemented and tested in the local fork. The observations below describe the original diagnostic build before that change.

**Keep the diagnostic build local.** The checkout of `ltspice-extensions` at `b077f4ff69a71b772476c69969a4d4ff89f92290` is clean. The [build script](../build.sh) instruments a temporary copy. There is no pending ngspice diff. A separate, opt-in speed improvement for sampled noise is worth developing and testing.

## Evidence for a speed improvement

[Comparison driver](forkcheck.py) · [Six frequency checks](fork_check.csv)

The same local binary ran the previous 400 kHz cell with a 1,024-point orbit and sampling at 0.90 T. Each run evaluated three offsets (1.96, 98,000.98 and 196,000 Hz). The normal evaluator and the optional separable evaluator both emitted contributions. Matrix and density dumps were off.

| Sidebands | Direct, s | Separable, s | Ratio | Largest sum of absolute source differences / total PSD |
|---|---:|---:|---:|---:|
| 13 (M = 6) | 8.06 | 4.73 | 1.70× | 9.6 × 10⁻¹⁷ |
| 53 (M = 26) | 27.41 | 10.64 | 2.58× | 9.2 × 10⁻¹⁷ |

Times are single end-to-end wall measurements, including startup and file handling. Agreement is at the same sideband order. **The low-frequency solution still depends strongly on order.** At 1.96 Hz the native PSD rises from 9.69 × 10⁻¹² to 1.13 × 10⁻¹⁰ V²/Hz between these settings. The [5,120-phase time-domain reference](spectra.csv) gives 4.26 × 10⁻⁹ V²/Hz. The speed result cannot establish convergence. The [time-domain adjoint](../timegrid.py) and phase attribution remain project-side experiments.

## Why the diagnostic patch should stay out

* [Instrumentation](../instrument.py#L13) writes fixed filenames in the working directory. The dumps are unversioned, native-format, overwritten on reuse and lack write and close error handling.
* [Density probes](../instrument.py#L34) perform extra device evaluations. Error returns from sample loading or device evaluation can bypass cleanup of the file, probe storage, source-law vector and pair array. Even a normal call probes source laws before checking whether the experiment is enabled.
* [Contribution logging](../instrument.py#L28) lacks an event identifier. In a local run KLU progress text interrupted a contribution line when stdout and stderr shared a file. The [local runner](../lab.py) now captures stderr separately and checks the sum against the native PSD. Parallel or multi-event output still needs a structured interface.

## Smallest useful simulator change

In the pinned fork, [dcpss.c](https://github.com/mandalsoumyajit/ngspice/blob/b077f4ff69a71b772476c69969a4d4ff89f92290/src/spicelib/analysis/dcpss.c#L1600) already computes individual powers. The single-point wrapper around line 1620 passes a null source-law vector. The non-phase sweep around lines 2098–2115 already handles `pnoise_separable`, law detection and workspace planning. The sampled event call around line 2169 is the candidate for acceleration. Changing the shared wrapper indiscriminately would also affect linewidth and phase calculations.

1. Start with the existing explicit `pnoise_separable` setting for sampled events. Check workspace and use the existing `pn_noise_laws` support test (lines 7359–7405). Reuse the law vector for the sweep and free it on every exit. Retain direct evaluation for unsupported cases, including BSIM4v7 tnoiMod 2. Keep automatic selection disabled for the new path until benchmarks cover more circuits.
2. Compare totals and per-source spectra for white, flicker, multiple apertures, multiple offsets, unsupported laws and tight workspace. Check default behavior, phase, linewidth, time-average and repeated library runs. Include the fork's [event](https://github.com/mandalsoumyajit/ngspice/blob/b077f4ff69a71b772476c69969a4d4ff89f92290/tests/compare_events.py) and [stability](https://github.com/mandalsoumyajit/ngspice/blob/b077f4ff69a71b772476c69969a4d4ff89f92290/tests/pss_stability.py) checks. These upstream regressions are pending. The table only tests this particular circuit.
3. Consider a separate contribution export if needed, keyed by event, offset and generator with deterministic ordering. Keep the LLRV-specific environment variables and binary probes out of that change.
