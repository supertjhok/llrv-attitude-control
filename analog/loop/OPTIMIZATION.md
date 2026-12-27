# Designing the analog pitch computer for a faster clock

**Start with the [100× circuit](candidate_100.cir)** for a one-second bench computation of the 100-second MIT pilot maneuver. Use [50×](candidate_50.cir) for a small timing advantage, or [200×](candidate_200.cir) to halve the bench time again. This study uses the nominal pilot, threshold and valve parameters of the [closed-loop experiment](README.md). The component distributions and all precision estimates are engineering assumptions for a prototype.

![Error as a function of time scaling](tradeoff.png)

## What the linear drift means

Let S be model seconds per bench second. A fixed physical delay τ consumes Sτ of modeled time. In an oscillator a small change in period also accumulates across cycles, so Δtₙ ≈ Δt₁ + (n−1) ΔP for the nth opening in the settled part of the run. The first opening here occurs before feedback from the initial jet can affect the controller. Its nominal shift is zero. The last opening has integrated the effect of hundreds of feedback decisions.

[delay.py](delay.py) compares four circuit configurations over thirteen speeds. With OPA189s and 20 kΩ feedback, firing 230 shifts by 12.693, 25.394 and 126.981 model ms at 100×, 200× and 1,000×. Dividing through by S gives nearly 127 µs of accumulated bench drift. There is no 127 µs delay element in the circuit. Near 200× the drift grows by about 111 model µs per opening, or 0.556 µs of bench time. The constant output time shift that best fits all 230 openings still has 7.376 ms RMS residual at 200×. Putting two fixed lags **inside** feedback gives just 0.00375 ms RMS residual. The latter is agreement between reduced and full numerical models.

For one inverting stage write gᵢ = 1/Rᵢ, g𝒇 = 1/R𝒇, A(s) = ωᵤ/(s + ωᵤ/A₀) and ωᵤ = 2π fᵤ. Its transfer function with a capacitor Cᵢ across the input resistor is

~~~text
H(s) = −(gᵢ + s Cᵢ) / (b₀ + s b₁ + s² b₂)
b₀ = g𝒇 + (gᵢ + g𝒇)/A₀
b₁ = C𝒇 + (gᵢ + g𝒇)/ωᵤ + (C𝒇 + Cᵢ + Cnode)/A₀
b₂ = (C𝒇 + Cᵢ + Cnode)/ωᵤ
~~~

For a summer the low-frequency group delay is b₁/b₀ − Rᵢ Cᵢ. At high DC gain this is approximately R𝒇 C𝒇 + (1 + R𝒇/Rᵢ)/ωᵤ − Rᵢ Cᵢ. For the following integrator, separate the near-origin integration pole. The fast pole contributes 2b₂/(b₁ + √(b₁²−4b₀b₂)), approximately 1/ωᵤ when the integration capacitor is large. This approximation is for the loop bandwidth and is not a broadband equivalence between delays and poles.

With identical amplifiers and both Cᵢ zero, the leading estimates are τrate ≈ R𝒇 C𝒇 + 2.5/ωᵤ and τangle ≈ 2R𝒇 C𝒇 + 5.5/ωᵤ. For the 8 MHz OPA189 approximation, 20 kΩ and 10 pF, these are **249.74 ns and 509.42 ns**. The transport experiment uses these same bench lags at every speed, with cubic interpolation of ideal feedback states. No lag was fitted to the firing times.

### Separate tests at 200×

All entries are nominal shifts of firing 230 in model ms relative to the matched ideal pilot. The four-stage circuit includes leakage and finite DC gain. The isolated tests omit both. The RC column makes the amplifiers ideal. The bandwidth column removes the 10 pF inverter feedback capacitors while retaining node capacitance. The effects need only add to first order.

| Amplifier | R𝒇 | Full circuit | Fixed lags | RC only | Finite bandwidth only |
|---|---:|---:|---:|---:|---:|
| OPA189 | 20 kΩ | 25.394 | 25.401 | 20.347 | 5.058 |
| OPA189 | 4.99 kΩ | 10.129 | 10.136 | 5.079 | 5.058 |
| OPA828 | 20 kΩ | 21.229 | 21.247 | 20.347 | 0.904 |
| OPA828 | 4.99 kΩ | 5.962 | 5.979 | 5.079 | 0.904 |

Thus fixed unity frequency explains one part of the slope. Changing R𝒇 at fixed gain and amplifier changes the slope substantially. At 1× the OPA189, 20 kΩ case actually gives −0.864 ms while fixed lags alone give +0.127 ms. Long bench runs allow charge leakage to matter. See [all 52 comparisons](delay.csv). The single-pole model uses the unity crossings and GBW proxy in the [component table](../PERFORMANCE.md). Real amplifiers require measured phase and noise gain.

## How the circuit was optimized

1. Preserve the four signal gains, the command, controller and time scaling. First remove the leading phase error by adding small capacitors in parallel with the A10 and A15 input resistors. For each pair choose Rᵢ Cᵢ close to the inverter lag plus the next integrator's fast lag. Round to 0.1 pF. The zero acts on the feedback signal in real time. No output time alignment is used for scoring.
2. Independently assign OPA140, OPA189 or OPA828 to A10, A5, A15 and A1. Choose each inverter feedback resistor from 3.32, 4.99, 10 and 20 kΩ, preserving gain with Rᵢ = 2R𝒇 for A10 and Rᵢ = R𝒇 for A15. Screen the two largest feasible integrating capacitors per stage from the 1, 2.2, 4.7 series up to 1 µF, with R5 = 0.4/(S C5), R1 = π/(1.8 S C1), integrator inputs ≤4 MΩ and nominal inverter load ≥2 kΩ. The 10 pF feedback and 15 pF node capacitances remain. Allocate 5 ppm residual gain error after trimming to two stages, leaving 25 ppm for the other two.
3. Use the [forward sensitivities](SENSITIVITY.md) around a phase-compensated OPA189 reference at each S. The model projects lag and gain changes through the Jacobian of the actual trajectory and 230 openings. The two capacitor derivatives also give the incremental lag sensitivities. For each metric, evaluate the mean square of the predicted waveform plus independent static variance. Scale bias contributions with resistance and part limits. Include unity frequency and small capacitance spread in the lag variance. This screen approximates the change in sensitivity between parts. Random process noise enters the subsequent nonlinear tests.
4. Minimize a sum of squared errors normalized by 0.001° attitude, 0.01°/s rate, 1 ms opening time and 0.1 ms width. These are equal-weight design scales chosen for comparison. Two other runs downweight timing or trajectory by 100. The fixed trim budget separates analytically from the part search. This accounts for 31,104 combinations per speed and 404,352 across the grid. The result is a sensitivity-screened selection, without a continuous global optimality guarantee.
5. Rebuild each finalist for 64 paired random draws. Apply the [previous noise and offset model](README.md) plus independent signed uniform ±10% unity frequency and ±0.2 pF errors on both inverter feedback and both added input capacitors. The comparison uses the earlier 4.99 kΩ design with 25 ppm per stage, OPA189 below 100× and OPA828 from 100× up. Recalculate the dynamics and noise covariance for each draw. Use the same random draws for competing designs. Static tolerances describe different builds, and are distinct from run-to-run noise on one board.

## Speed and error

These are RMS errors across time or firings and 64 runs at each clock rate. Timing is in model ms. Each trajectory is compared at equal time, with no phase correction. The 100 s bench horizon scales as 100/S and excludes reset, acquisition and the event-matching guard. All balanced designs retained all 230 openings in the 100 s window for these trials.

| S | Bench time | Attitude (°) | Rate (°/s) | Opening (ms) | Width (ms) | Last opening RMS (ms) |
|---:|---:|---:|---:|---:|---:|---:|
| 1 | 100 s | .00138 | .00278 | .603 | .0407 | 1.028 |
| 10 | 10 s | .000250 | .000509 | .111 | .0102 | .157 |
| 50 | 2 s | .000120 | .000417 | .0919 | .00894 | .122 |
| 100 | 1 s | .000117 | .000451 | .0994 | .00897 | .140 |
| 200 | 500 ms | .000128 | .000602 | .133 | .00906 | .210 |
| 500 | 200 ms | .000206 | .00133 | .295 | .00966 | .511 |
| 1,000 | 100 ms | .000370 | .00262 | .581 | .0116 | 1.007 |
| 2,000 | 50 ms | .000544 | .00238 | .529 | .0669 | .886 |
| 5,000 | 20 ms | .000891 | .00570 | 1.265 | .0677 | 2.19 |
| 10,000 | 10 ms | .001614 | .0114 | 2.532 | .0703 | 4.38 |

At 50–100× the error curves are broad and shallow. The ordering within that band changes across samples. At 200× the matched comparison is 0.00246° to 0.000128° and 3.45 ms to 0.133 ms. At 5× the earlier circuit slightly wins on all four metrics. At 2,000× the selected rate pair changes to OPA828 while the angle pair remains OPA189. Width error rises even though opening RMS decreases. Faster clocks need a separate width criterion when impulse accuracy matters.

[Screened components](designs.csv) · [Nonlinear results](tradeoff.csv) · [Balanced designs on the speed, angle and opening Pareto frontier](frontier.csv) · [Each firing](optimized_firings.csv)

### Starting values

The [100× deck](candidate_100.cir) uses OPA189 parameters throughout. A10 has 6.64 kΩ input, 3.32 kΩ feedback and 12.5 pF input compensation. A15 has 3.32 kΩ input and feedback with 28.0 pF input compensation. Both include a total 10 pF feedback capacitor. A5 uses 470 nF with 8.51064 kΩ. A1 uses 1 µF with 17.45329 kΩ. Trim A15 and A1 most closely. These are effective values including stray capacitance. Measure the actual capacitors and calibrate the associated resistors. The screening assumptions do not guarantee 5 ppm performance from stock parts.

The local standalone decks cover [50×](candidate_50.cir), [100×](candidate_100.cir), [200×](candidate_200.cir), [1,000×](candidate_1000.cir) and [5,000×](candidate_5000.cir). They contain the corresponding resistor values, so changing S alone does not retime them. The physical model includes the simplified single-pole op amp, a noiseless output buffer and ideal controller electronics. The decks omit the stochastic terms. Check load drive, input capacitance, phase margin, higher poles, chopper artifacts, dielectric absorption and drift before building.

### Independent stress set

In [32 different draws](stress.csv) at 100×, opening RMS was 0.134 ms, rising to 0.198 ms for ±20% unity frequency and ±0.5 pF, or 0.148 ms with all four gains trimmed to 25 ppm. Removing just the lead capacitors gave 2.43 ms. The 8 kHz fixed-step version gave 0.115 ms. At 1,000× the wider tolerance case reached 1.57 ms versus 0.755 ms standard. The absolute accuracy of predictions at the fastest speeds depends strongly on parasitics. All component spreads are assumptions for comparing designs, without measured production distributions.

## Numerical accuracy and reproduction

For a dedicated convergence check see [LTspice time steps](MESH.md). The nominal [five-speed LTspice cross-check](spice_check.csv) uses the default 500 µs maximum in model time. The fixed-step calculation uses 125 µs and interpolated valve crossings. They agree on the first 460 transitions, with maximum time difference below 0.118 model ms across the ten compensated and uncompensated decks. The closer 200× comparison measures the differential effect more accurately than individual absolute times. A heap fault on one batch run cleared on the driver's single retry.

Run from this folder with the [parent prerequisites](README.md). The first block needs no LTspice. The second performs the independent simulator checks.

~~~powershell
$env:OPENBLAS_NUM_THREADS = '1'
python delay.py
python optimize.py
python stress.py
python plot_tradeoff.py
python -m unittest -v test_optimization test_loop
~~~

~~~powershell
python optimized_spice.py
python mesh_spice.py
python mesh_report.py
~~~

The scripts write their results in this directory. [optimize.py](optimize.py) defines the weights, component screen and random seeds. [stress.py](stress.py) defines the held-out cases. [delay.py](delay.py) constructs an independent rational transfer model and the two delay models.
