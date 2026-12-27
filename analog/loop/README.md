# LLRV pitch under feedback

**Follow-up studies** · [Delay mechanisms and optimized designs](OPTIMIZATION.md) · [Adaptive time-step checks](MESH.md) · [TI macromodels and revised phase compensation](ti/README.md) · [Switched-capacitor integrators and ramp readout](sc/README.md)

The results below describe the original uncompensated sweep. The follow-up adds two capacitors, independent stage selection, tolerance screening and matched LTspice step-size tests.

**Timing is the main source of trajectory error at high speed.** In the 100-second MIT step response, small changes in the oscillation period accumulate over 230 valve openings. At 200× with four OPA189s and 20 kΩ inverter feedback, the last opening is 25.39 model ms late on average. The 229 complete pulses have only 0.116 ms RMS width error. Matching the attitude traces by opening time reduces their RMS difference from 0.00902° to 0.000188°. Time alignment is a diagnostic. The accuracy numbers below use the original clock.

[Individual firings](firings.csv) · [Time histories](trajectories.csv) · [All experiments](summary.csv) · [Analytic sensitivities](SENSITIVITY.md) · [LTspice](pilot_hardware.cir)

![Trajectory error and firing delays](timing.png)

## Component choices

The test uses the normalized [MIT pilot](../../llrv.py), the four Bell pitch stages and the [modern hardware assumptions](../PERFORMANCE.md). One normalized unit represents 0.1 rad or 0.1 rad/s. The four amplifiers belong to two groups, A10 and A15 inverters and A5 and A1 integrators. 189, 828 and 140 denote OPA189, OPA828 DGN and OPA140, respectively. S is model seconds per bench second.

### Baseline hardware

Each row gives the lowest measured RMS angle error among the five amplifier combinations tested at that speed. Rsum is 20 kΩ. C is the value of each integration capacitor. Times in the last two columns are **model milliseconds**. Positive means later. The spread is one standard deviation across trials.

| S | Bench run | C | Inverters / integrators | RMS angle | RMS angular rate | Firing 230 shift ± SD | RMS width error |
|---:|---:|---:|---|---:|---:|---:|---:|
| 1 | 100 s | 1 µF | 189 / 828 | 0.00146° | 0.00251°/s | −0.830 ± 0.356 | 0.041 |
| 5 | 20 s | 1 µF | 189 / 189 | 0.000495° | 0.00135°/s | +0.470 ± 0.174 | 0.012 |
| 10 | 10 s | 1 µF | 189 / 189 | 0.000501° | 0.00319°/s | +1.21 ± 0.15 | 0.011 |
| 20 | 5 s | 1 µF | 189 / 189 | 0.000920° | 0.00664°/s | +2.55 ± 0.15 | 0.015 |
| 100 | 1 s | 100 nF | 828 / 828 | 0.00400° | 0.0277°/s | +10.61 ± 0.39 | 0.088 |
| 200 | 0.5 s | 100 nF | 828 / 828 | 0.00767° | 0.0554°/s | +21.28 ± 0.36 | 0.122 |
| 1,000 | 0.1 s | 10 nF | 828 / 828 | 0.0371° | 0.271°/s | +106.17 ± 0.36 | 0.492 |
| 10,000 | 10 ms | 1 nF | 828 / 828 | 0.112° | 0.813°/s | +1061.0 ± 0.38 | 4.85 |

At the fastest speeds the error can decrease when the phases cycle back toward each other. Firing order and accumulated delay are more informative there. A smaller angle error at 10,000× than at 5,000× does not imply more accurate timing.

### Resistor experiment

The inverter feedback time constant Rsum × 10 pF is fixed in hardware. It occupies more model time as S increases. Lowering Rsum to 4.99 kΩ reduces this time constant from 200 ns to 49.9 ns. Set A10 input resistance to 9.98 kΩ and A15 input to 4.99 kΩ to preserve gains. This experiment relaxes the original 10 kΩ load screen. The minimum nominal resistive load is about 4 kΩ. Check stability, drive and parasitic capacitance on a prototype. The LTspice deck has an ideal output buffer.

| S | Four amplifiers | Rsum | RMS angle | Last opening shift | SD of shift | RMS width error |
|---:|---|---:|---:|---:|---:|---:|
| 20 | OPA189 | 4.99 kΩ | 0.000393° | 1.00 ms | 0.153 ms | 0.010 ms |
| 200 | OPA189 | 4.99 kΩ | 0.00360° | 10.13 ms | 0.172 ms | 0.046 ms |
| 200 | OPA828 | 4.99 kΩ | 0.00253° | 6.03 ms | 0.389 ms | 0.079 ms |
| 1,000 | OPA828 | 4.99 kΩ | 0.0107° | 29.93 ms | 0.380 ms | 0.155 ms |

For a **precision prototype**, start with the first row. For **throughput**, try the 200× OPA828 configuration. Both use R5 = 20 kΩ and R1 ≈ 87.266 kΩ. Use 1 µF at 20× and 100 nF at 200×. Pick the OPA189 at 200× if variation between repeated builds matters more than mean timing error. [Full resistor comparison](feedback.csv) and [individual pulses](feedback_firings.csv).

For the 200× OPA828 configuration at 4.99 kΩ, the mean opening delays for firings 10, 50, 100, 200 and 230 are 0.254, 1.312, 2.624, 5.235 and 6.027 model ms. Divide by 200 to get the bench delay. The final 6.027 ms corresponds to 30.1 µs on the bench. Width errors need not grow with the opening error because both edges drift together.

## What was simulated

- The normalized command steps to 1 at 1 model second. The pilot has 100 ms delay, gain 2, velocity feedback 2 and the original stick breakout. The rate filter is 40 ms. Relays switch at ±0.2, followed by 40 ms valve delay and 50 ms rocket dynamics. All these times scale as 1/S in hardware. Firing means the delayed electrical valve command becoming nonzero. The rocket state then builds continuously.
- The 200 lb-ft pitch drive uses 1.6 V at the 4 V per 500 lb-ft scale. A5 is 2 V per normalized rate unit. A1 is 3.6/π V per normalized attitude unit. P4 is 1.8/π to match the Python reference exactly. R5 = 0.4/(S C), R1 = π/(1.8 S C). There is no extra endpoint readout filter inside this loop.
- [loop.py](loop.py) propagates the eight circuit states and rocket state with the matrix exponential. [pilot.cpp](pilot.cpp) advances the delayed nonlinear feedback. It integrates the active fraction of stick breakout and interpolates valve crossings within each 0.5 ms model interval. A 513-point step-response table accounts for fractional valve on-time. The sampling grid scales with model time. Recorded attitude and rate use 5 ms spacing. The exported example trajectories are thinned to 50 ms.
- The baseline sweep covers 13 speeds and five amplifier assignments. At each point it uses one nominal run, 64 fixed-parameter draws, 32 noise-only runs and 64 combined runs, for 10,465 simulations. Reusing seeds across designs reduces comparison noise. The 64 combined trials are the basis for the tables. The sweep is a design screen with a specified capacitor schedule. It does not find a continuous global optimum.
- Static spread uses independent signed uniforms over the 25 °C maximum offset and bias magnitudes in the [part table](../PERFORMANCE.md) and ±25 ppm residual gain per stage. These are assumed distributions. Gain trims rescale the accumulated signal at the two feedback taps. Products between gain and offset errors are approximate. Bandwidth and insulation time are nominal. The nonlinear system cannot use the open-loop subtraction of a zero run to undo a switching decision.
- White voltage, current and resistor noise enter through the full discrete state covariance, preserving correlations among nodes. Reset uses independent kT/C errors. A sampled 1/f voltage process is synthesized from 0.01 Hz to 100 S Hz in 5 ms model blocks, treating frequencies below half the first spectral bin as constant within one run. There is no extra white-noise draw at the comparator. Unresolved crossings inside a time step and the high-frequency noise response remain limitations.
- A timing match must have the same direction and be within 180 ms of the predicted opening, carrying forward the previous matched phase. This tracks accumulated shifts larger than one period. The algorithm is local and assumes a gradual drift. It flags a missing counterpart, and the sweep stops if any reference opening cannot be matched. An added pulse ahead of the next expected one counts as extra. Tests include inserted, deleted and reversed pulses.
- The first 100 s define the trajectory comparison. A 2 s guard allows delayed openings beyond this boundary to be matched. The guard is excluded from reported bench times, as are reset and acquisition overheads. Firing 230 begins at 99.951921 s in the reference. The last closing and width columns are blank because it is still open at 100 s. With baseline OPA828s only 229, 228 and 227 openings occur inside 100 s at 1,000×, 5,000× and 10,000× respectively. All 230 were matched with the guard, without extra openings in the matching window.
- RMS averages squared error across time and trials. Scatter is the RMS over time of the across-trial standard deviation. Mean opening offsets are signed. The per-firing 5th and 95th percentiles describe the draws. Aligned error uses a piecewise linear time map between matched openings over the common interval. It measures shape and discards timing information.

## Checks and limitations

The ideal kernel matches [llrv.py](../../llrv.py) through 100 s, including all 459 changes of valve state to within the original sample interval. At seven nominal hardware settings, [LTspice](verify_spice.py) and this model agreed in sequence on at least 467 edges over 102 s, with maximum edge discrepancy below 0.491 model ms and normalized attitude RMS difference below 0.000030. This limits how finely to interpret absolute timings. The 2 kHz versus 8 kHz [mesh comparison](convergence.csv) changed the relative drift of firing 230 by at most 0.009 ms across ten nominal designs with a matched reference at each resolution. [Stochastic mesh checks](noise_mesh.csv) show that jitter estimates vary more than the mean trajectory errors. At 200× with 4.99 kΩ OPA828s, 32-run estimates of the final SD range from 0.315 to 0.396 ms.

These are model predictions for a single pitch axis. The controller, dead zones, comparator thresholds, delays and rocket parameters are nominal. Noise and component spread apply to the four pitch amplifiers and associated passives. Comparator hysteresis, clock jitter, board leakage beyond 10,000 s insulation time, saturation recovery, temperature and physical jet variability would need further data. The modeled stage peaks stayed below 1.18 V on the baseline grid.

## Reproduce locally

Use Python with NumPy 2+, SciPy, Matplotlib and a C++17 g++ compiler. Set CXX to its path if needed. The first run builds a local shared library in build/. Commands below run from this directory. Each analysis writes its own outputs beside its script. Use --out scratch for a custom sweep.

~~~powershell
$env:OPENBLAS_NUM_THREADS = '1'
python -m unittest -v test_loop
python sweep.py
python sensitivity.py
python derivatives.py
python plot_loop.py
python verify_spice.py
~~~

The LTspice verification is optional. It uses the installation and batch checks from the [parent reconstruction](../README.md). The simulator occasionally exits with a Windows access or heap fault. The driver retries once and rejects incomplete traces. The completed seven-case check passed.
