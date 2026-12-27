# A clocked analog pitch computer

**Follow-ups** · [Differential bottom-plate switching and a multiplier-free ramp circuit](gen2/README.md) · [SKY130 differential OTA, common-mode feedback and correlated double sampling](sky130/README.md)

[Switch-level circuit at 200×](ramp_2000_200.cir) · [Same capacitors at 500×](ramp_2000_500.cir) · [Waveforms and timing](performance.png) · [Continuous benchmark](../ti/README.md)

**The critical choice is how to feed the continuous pilot.** A sample-and-hold hides large charge-transfer glitches, but the pilot's hard dead band then sees a staircase. During the sustained oscillation the firing interval can lock to the clock. A readout that extrapolates a short ramp from each sampled state and slope largely removes this error. The integrators themselves still transfer one analog charge packet per update. There is no ADC or DAC.

I would prototype the ramp version at **2,000 updates per model second, 400 kHz, 200×**, with separate gain and timing trims. This is a modern variant of the [Bell reconstruction](../../README.md). It is a simulation. For an accuracy-first build today, the previously tuned continuous circuit has much stronger full-duration SPICE evidence.

![Two switched-capacitor stages, clock schedule and analog ramp readout for the 1,000-update experiment](core.png)

The drawing shows the initial 1,000-update circuit. For the recommended 2,000-update experiment, halve both flying capacitors, keep both feedback capacitors and double the clock frequency at the same speed. The [generator](circuit.py) and supplied netlists retain full precision.

## 1. Charge transfer and time scaling

Let S be model seconds per bench second, f the physical clock in Hz, N = f/S updates per model second, h = 1/N model seconds and T = 1/f bench seconds. A 100 s maneuver takes 100/S bench seconds and 100N charge transfers per integrator. This is analog solution time. LTspice wall time is much longer.

A grounded flying capacitor samples the upstream amplifier during S5 or S1. After a break of 0.02 T it transfers its charge to a virtual ground during X5 or X1. The feedback capacitor stores the state. Ignoring leakage and incomplete settling, one transfer produces

    ΔVout = −(Cs/Cf) Vin
    Iavg  = f Cs Vin                    Req = 1/(f Cs)
    H(z)  = −(Cs/Cf)/(1 − z⁻¹)

Here H indexes the output immediately after the corresponding packet. The actual sample, transfer and read times below matter when closing the loop. The averaged resistance alone loses that information.

A10 converts 1.6u into −0.8u, where u is normalized thrust. A15 converts V5 into −2q. With q = V5/2 and θ = πV1/3.6, the ratios and staggered updates are

    Cs5/Cf5 = 2.5/N                 Cs1/Cf1 = (1.8/π)/N
    q[k] = q[k−1] + h u((k + 0.5)h)
    θ[k] = θ[k−1] + h q[k]

The angle stage samples the **updated** rate, half a cycle later. Each normalized angular unit represents 0.1 rad. The solver uses the original continuous pilot, its 100 ms delay, a hard ±0.2 dead band, a 40 ms filter, a relay at ±0.2, a 40 ms valve delay and a 50 ms rocket time constant. All are in model time. Only the two plant integrators have switched to discrete time.

| N | Cs5 / 4 nF | Cs1 / 10 nF | Clock at 200× | S at 1 MHz | 100 s at 1 MHz |
|---:|---:|---:|---:|---:|---:|
| 500 | 20 pF | 11.459 pF | 100 kHz | 2,000× | 50 ms |
| 1,000 | 10 pF | 5.730 pF | 200 kHz | 1,000× | 100 ms |
| 2,000 | 5 pF | 2.865 pF | 400 kHz | 500× | 200 ms |
| 4,000 | 2.5 pF | 1.432 pF | 800 kHz | 250× | 400 ms |

At fixed N, changing f changes S with exactly the same capacitors. In the test harness the pilot and actuator delays must also be scaled. At fixed f, increasing N improves time resolution at the expense of solution speed and smaller flying capacitors for the chosen feedback capacitors. Clock frequency calibration sets absolute bench time. Ideal amplitudes remain continuous, with practical resolution set by noise, charge errors and headroom.

## 2. Build the readout before closing the loop

For the 1,000-update case the 200 kHz TI step tests show peak raw rate excursions of **44.8 normal steps for OPA189 and 7.24 for OPA828**. These are short excursions relative to the pre-transfer plateau, measured for a constant full-scale input. They are not the final step error. A continuously connected comparator could respond to them. Track only the late, settled part of the transfer.

- **Hold.** Read q in [0.80, 0.90] T and θ in [1.30, 1.40] T relative to cycle k. The diagram wraps the angle read around the clock boundary.
- **Predictive hold.** Midpoint integration puts q[k] near (k+1)h and θ[k] near (k+1.5)h. The hold centers are about 0.30h later. Add 0.30h times the local derivative to each readout to cancel the mean delay.
- **Ramp.** Track the state and derivative on separate 1 nF capacitors. At the start of each read, reset a local sawtooth r to −0.2 and increase it by one over T. Return Q = held(q) + rh held(u) and Y = held(θ) + rh held(q). This gives the controller a continuous slope between updates. It is causal extrapolation, with small corrections at each update. The predicted values do not feed the next charge transfer.

The last option costs two extra track-and-holds, synchronized ramps and two analog products. The LTspice decks use ideal buffers, behavioral multipliers and clock sources. Transfer switches have 1 kΩ on resistance, read switches 10 Ω. Switch overlap is checked in the step runs. Neither a complete discrete multiplier implementation nor real switch feedthrough is implied.

## 3. Firing accuracy

[Per-opening times, signs and pulse width errors](firings.csv) · [All clock phases](timing.csv) · [Noise and ratio experiments](spread.csv)

![Transfer glitches, timing, clock locking and uncertainty](performance.png)

The [event-driven solver](solver.cpp) propagates the filter exactly on each constant or linear segment, splitting at the pilot dead band. It locates relay threshold crossings within segments, queues valve transitions and integrates thrust exponentially. **Valve times are never rounded to a clock tick.** In the reduced model the read is instantaneous at the opening of the track window. The physical netlist has a finite acquisition interval.

| Method | N | Openings by 100 s | Opening RMS (ms) | Width RMS (µs) | Attitude RMS (°) |
|---|---:|---:|---:|---:|---:|
| Hold | 1,000 | 229 | 95.22 | 836 | 0.0562 |
| Predictive hold | 1,000 | 230 | 29.47 | 203 | 0.0179 |
| Predictive hold | 2,000 | 230 | 2.414 | 88.0 | 0.00150 |
| Ramp | 1,000 | 230 | 0.0372 | 1.04 | 0.0000230 |
| Ramp | 2,000 | 230 | 0.0112 | 0.446 | 0.00000699 |
| Tuned continuous OPA189, previous full TI simulation at 200× | — | 230 | 0.0222 | 0.941 | 0.0000175 |

**The SC rows above are ideal packet-model predictions.** The continuous row is a separate nominal macromodel result with its own matched ideal reference. It provides scale only. The apparent factor-of-two advantage at N = 2,000 is smaller than some of the discrepancies observed in direct circuit checks.

All errors are in model time. Divide by S for bench time. The table uses the aligned command and the [same-direction event matcher](../sweep.py) with a 2 s guard to follow all 230 reference openings. The hold case's last opening falls after 100 s. Width uses the 229 reference pulses that end before 100 s. Attitude uses 100,003 equally spaced midpoint comparisons without phase alignment. The reference integrates at 128 kHz model rate, sampled at 32 kHz for interpolation. Refining from 64 to 128 kHz moves the last reference opening by 0.30 µs. Sub-microsecond results at very large N should be treated as convergence indicators.

The continuous late interval is approximately 430.2769 ms. At N = 1,000 the predictive hold locks to 430 clocks, or 430.000 ms. At N = 2,000 it alternates between two intervals averaging 430.250 ms. At N = 2,500 it locks to 1,076 clocks, or 430.400 ms. This explains why more updates sometimes make timing worse. Shifting command onset over eight clock phases gives 28.87–29.58 ms RMS at N = 1,000 with predictive hold. Ramp errors span 36.9–59.1 µs at N = 1,000 and 9.48–13.54 µs at N = 2,000. See [all 384 timing runs](timing.csv). The ramp's smooth-signal error scales roughly with h². The hard thresholds preclude a universal power law.

## 4. What LTspice verifies

[Step and glitch data](bench.csv) · [Positive and negative test pairs](bipolar.csv) · [Direct valve checks](check.csv) · [TI library manifest](../ti/sources.csv)

The step bench drives ±1.6 V for 32 cycles in separate runs. It differences the two polarities to remove common offset, drops the first eight increments and fits the angle increment against the actual rate. A fitted intercept captures the residual dependence on the rate increment. The single-polarity table includes offset and startup effects. Use the bipolar table to assess gain.

At N = 1,000, OPA828 rate gain error is about −0.2 ppm at 1 MHz, −2.8 ppm at 2 MHz, −710 ppm at 5 MHz and −3.45% at 10 MHz. The 200 kHz OPA189 result is about −18 ppm and shows appreciable interstage settling error. The OPA828 rate changes by less than 0.01 ppm in the tighter 200 kHz refinement. Sub-ppm nominal predictions do not establish absolute accuracy. The OPA828 even-polarity rate bias is about −31 ppm of normalized full thrust in the step test. Both DC and gain need calibration.

The acquisition residue for a stiff source is roughly exp(−0.40 T/(Ron Cs)). For a target ε this alone requires f ≤ 0.40/[Ron Cs ln(1/ε)]. At 10 pF, 1 kΩ and ε = 10 ppm that gives 3.47 MHz. The amplifier, transfer, clock edges and read circuit impose further limits. A 10 Ω, 1 nF read path gets 10 time constants at 1 MHz and only 2 at 5 MHz. At fixed 1 MHz the measured rate gain error changes from −77 ppm at N = 250 to about −0.11 ppm at N = 2,000 as the flying capacitance shrinks. There is no universal maximum clock for the amplifier alone.

| Direct ramp run | Clock | Compared valve edges | Largest absolute difference from reduced model |
|---|---:|---:|---:|
| Ideal amplifiers, N = 1,000, 200× | 200 kHz | 3 | 3.59 µs |
| OPA828, N = 1,000, 200× | 200 kHz | 17 | 34.4 µs |
| OPA828, N = 2,000, 200× | 400 kHz | 3 | 15.4 µs |
| OPA828, N = 2,000, 500× | 1 MHz | 3 | 13.5 µs |

At 200 kHz, halving the maximum step and tightening relative tolerance changes the first three OPA828 ramp edges by under 0.3 model µs. The short direct decks skip 0.99 s of initial zero command, an integer number of cycles. Add 0.99 s to their scaled time stamps. This avoids simulating idle cycles but changes exposure to startup drift. The 17-edge case ends at 5.01 s. Shorter cases end at 2.01 s. The direction and number of transitions agree in these windows. No 100 s TI switched transient was used. Long-run TI error cannot be inferred by multiplying these differences by the number of firings.

## 5. Sensitivities and design constraints

For small perturbations to transfer gain in bench time,

    δg/g ≈ δf/f + δCs/Cs − δCf/Cf + δA/A − εsettle

A is the driving amplifier gain. For error per clock tick omit the frequency term. Correlated capacitor drift cancels to first order. The real effective ratio includes the switched-node parasitic. A common timebase error also affects the controller if it shares the same clock.

**Parasitics and charge.** This single-ended grounded-plate circuit intentionally makes a difficult case visible. A capacitor to ground at the switched node joins Cs directly. Adding 0.2 pF to both OPA828 stages at N = 1,000 changes gain by +2.00% and +3.49% in the bipolar runs. At N = 2,000 even an uncorrected 1 fF adds 200 and 349 ppm respectively. A residual signed charge Qinj per transfer gives a normalized derivative bias N a Qinj/Cf, where a = 0.5 or π/3.6. With 0.1 fC at N = 2,000 that is 25 and 17.5 ppm of a unit derivative. These charges are illustrative residuals after cancellation. The ideal switch model has no intrinsic channel charge.

**Thermal sampling.** The conditional model assigns independent kT/C noise at acquisition and transfer, once each, plus a reset and a read pedestal. Its per-channel normalized standard deviations are

    σpacket = a √(2 kB Tkelvin Cs) / Cf
    σreset  = a √(kB Tkelvin / Cf)
    σread   = √(kB Tkelvin / 1 nF)

At 298.15 K and N = 2,000 these are 25.4 and 13.4 nV per packet in normalized voltage units, approximately 0.5 µV at reset and 2.03 µV per state read. In an isolated integrator, packet variance after t model seconds is Nt σpacket². At fixed Cf, Cs scales as 1/N, so this contribution is approximately independent of N. Increasing both capacitors by K at fixed ratio reduces rms thermal voltage by √K and injection sensitivity by K. It increases driver load, switching energy and settling time at fixed switch resistance. Clocked dynamic power scales approximately as f Σ C(ΔV)² for full charge/discharge cycles, plus clock and amplifier power. The same number of transfers at higher speed need not use less switching energy.

**Closed-loop budgets.** The [32-draw tests](spread.csv) use independent uniform effective ratio errors within ±25 ppm per stage, drawn once per maneuver, and/or independent Gaussian thermal draws. All use the aligned command. The metric pools squared errors over 230 openings and all draws, including nominal error. These are conditional examples. They omit amplifier broadband and flicker noise, sampling aliases of that noise, derivative-hold noise, random clock jitter, multiplier nonlinearity, leakage drift and layout-specific feedthrough. The earlier continuous noise spectra cannot simply be reused for this periodically switched network.

| Ramp N | Ideal RMS (µs) | Thermal only (µs) | Ratios only (µs) | Both (µs) | Last opening SD, both (µs) |
|---:|---:|---:|---:|---:|---:|
| 500 | 240 | 245 | 249 | 255 | 64 |
| 1,000 | 37.2 | 42.3 | 56.8 | 60.8 | 69.9 |
| 2,000 | 11.2 | 27.1 | 40.4 | 50.5 | 78.7 |
| 4,000 | 2.47 | 24.3 | 37.2 | 47.2 | 76.0 |

The [separate deterministic corners](corners.csv) are more consequential. At N = 2,000 and 200× the fitted TI gain and rate bias alone give 43.8 µs RMS. An extra 1 fF on both switched nodes gives 791 µs. Moving both reads and their ramps 10 bench ns late without correcting the ramp origin gives 601 µs at 200× and 1,482 µs at 500×. The 10 ns test is a systematic skew relative to the transfer schedule, not random jitter. Its phase in cycles is f δt. A calibrated ramp should move its starting value by that phase. The fitted-gain scenario uses the measured step slopes and interstage intercept. It omits startup, higher-order settling and angle offset.

**Decision.** Use the ramp only if the additional circuitry is acceptable. Start at N = 2,000. Measure both signed increments, null zero-input drift, trim the effective ratios and calibrate read timing at each clock. Compare plus and minus steps at several amplitudes, including near zero. A differential implementation with bottom-plate switching and dummy-switch cancellation is worth testing before a PCB. Increasing N further without addressing those errors buys little. The continuous design avoids charge injection and clock locking, while the SC version offers straightforward clock tuning and repeatable charge ratios. A fully discrete-time controller would be a different experiment.

## Reproduction

Start here with NumPy, SciPy, Matplotlib and a C++17 compiler. The solver uses the same compiler search as [the parent study](../loop.py). For the TI decks extract OPAx828.LIB and OPAx189.LIB into ../ti/vendor using the [existing manifest](../ti/sources.csv). Libraries and raw traces stay local. Set LTSPICE_EXE to the batch executable if needed.

- [Ideal deck](pitch_ideal.cir), [TI predictive hold](pitch_828.cir), [TI ramp](ramp_828.cir) and [step bench](step_828.cir) use N = 1,000. The ideal deck runs without libraries.
- [200× ramp](ramp_2000_200.cir) and [500× ramp](ramp_2000_500.cir) use N = 2,000. Plot V(rate), V(attitude), V(switched), V(q) and V(y).
- To regenerate the reduced timing and uncertainty tables without LTspice, run the following from this folder.

```text
python study.py --tables
python spread.py
python schematic.py
python -m unittest -v test_sc
```

The tests read the checked-in circuit comparisons and skip one optional raw-trace check if needed. To rebuild all tables and plots from scratch, run the batches in order. They cache matching successful simulations under runs/.

```text
python bench.py
python bench.py bipolar
python bench.py loop
python bench.py speed
python study.py
python spread.py
python schematic.py
python plot.py
python -m unittest -v test_sc
```
