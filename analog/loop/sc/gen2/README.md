# Differential switched-capacitor pitch computer

[200× circuit probe](bench_200.cir) · [500× circuit probe](bench_500.cir) · [Schematic](switchgear.png) · [Full-maneuver estimates](summary.csv) · [First generation](../README.md)

**Open the reference switch first. Put the dummy switch on the hold capacitor. Trim the ramp and its release time together.** I would start at 400 kHz and 200×. The 1 MHz design reduces solution time from 0.5 to 0.2 bench seconds, with less margin for skew and initial acquisition. All reported timing errors are in model time.

![One mirrored bridge arm and its current-pump readout](switchgear.png)

## What changed

The first design grounded one plate of each flying capacitor. Any capacitance between the switched plate and ground joined the signal capacitor directly. In this design both plates move.

1. During acquisition, IN drives plate P with Vin and REF holds plate B at ground. Charge on B is −Cs Vin.
2. REF opens at 0.500 T while P is still driven. IN opens at 0.512 T. This order fixes the sampled charge before disconnecting the signal. At 400 kHz the nominal separation is 30 ns. At 1 MHz it is 12 ns.
3. SUM connects B to the virtual ground at 0.540 T. ZERO grounds P at 0.560 T. Charge conservation at B gives ΔVo = +(Cs/Cf) Vin. SUM opens before ZERO. The next stage runs half a period later.

Capacitance from P to ground discharges into the driver or ground. Capacitance from B to ground has ideally zero voltage change between the two settled endpoints. Both affect transient settling. A stray **between** P and B still adds directly to Cs. A stray across Cf matters too.

The resulting noninverting transfer eliminates the two sign inverters. Each stage now has two mirrored OPA828 integrators, with separate virtual grounds and opposed signals. Rate uses ±0.8u and a 5 pF / 4 nF pair. Angle uses the two rate amplifier outputs through 100 Ω isolators and a 2.86479 pF / 10 nF pair. The normalized outputs are q = (V5a − V5b)/4 and θ = π(V1a − V1b)/7.2. This preserves the positive rate and angle increments of the first design. Each arm resets separately. The paired amplifiers have no active common-mode servo.

## Direct LTspice evidence

![Switch order, dummy cancellation, measured transient and timing projections](results.png)

[25 paired bridge cases](bridge.csv) · [Readout transfer tests](hold.csv) · [71 cascaded probes](chain.csv)

### Plate capacitance and switch timing

The bridge bench drives the two stages independently at both polarities. The gain estimate uses four settled increments per polarity in a seven-cycle burst. Comparing the same topology at 400 kHz with 0 and 0.2 pF per plate gives the following changes.

| Gain change with added 0.2 pF | Rate | Angle |
|---|---:|---:|
| Grounded single-plate topology, calculated at N = 2,000 | +40,000 ppm | +69,813 ppm |
| Two-plate bridge, nominal solver settings | −5.68 ppm | −5.15 ppm |
| Two-plate bridge, tighter solver settings | −4.28 ppm | −7.12 ppm |

The first row is ΔC/Cs at the new capacitor sizes. The earlier measured +2% and +3.49% used twice the flying capacitance. Absolute gain varies with solver settings. For example, the rate error with 0.2 pF changes from +1.33 to +10.91 ppm. The **large reduction in sensitivity** is better supported than any individual ppm value.

| Turn-off sequence | Rate error | Angle error |
|---|---:|---:|
| Signal first, tighter run | 1.181% | 1.631% |
| Simultaneous, nominal run | 280 ppm | 1,804 ppm |
| Reference first, tighter run | 10.9 ppm | 16.0 ppm |

The [bridge sweep](sweep_bridge.py) also varies clock skew between complementary gates, switch width, input level, common plate loading, speed and N. Nominal widths are 12 µm NMOS and 24 µm PMOS at 2 µm length. Both polarities have 2 ns edges with ±5 V gates. These are exploratory Level 1 devices with body effect, overlap, junction and intrinsic capacitances. LTspice flags the PMOS length as short for this model. Channel charge partition and feedthrough depend on the model and edge shape. This is not a characterized commercial switch or a PDK.

### Where charge cancellation helps

At 1% width difference between arms, adding half-size dummy gates to the bridge reference and summing switches raised the rate bias from 5.4 to 96.6 ppm of a unit derivative. The common-mode rate-output drift estimate rose from 2.55 to 38.5 mV per model second. A short-run extrapolation that large would consume volts of headroom. The selected bridge omits those dummies.

On the hold node the opposite was true. With q starting at 0.2, θ at 1 and u at −0.5, the half-width dummy reduced the magnitude of the mean angle error at 200× from 1,756 to 3.34 µV in the long-window circuit. Peak glitches remained around 2.2 mV. A small mean alone is a poor criterion ahead of a hard dead band.

### Multiplier-free reconstruction

Each channel uses two more OPA828s in matched Howland current pumps. With hold voltage H on the positive input and equal 2 kΩ input and feedback resistors, a drive of −d gives a pump output 2H + d. Equal resistors R from that output to H and from H to ground leave a net charging current d/R. While the gate is open, dH/dt = d/(R Ch). The continuous derivatives are thrust for rate and raw rate for angle. Mirror the signs for the other arm. This replaces the former ideal ramp product. It also creates a new requirement for resistor matching and a clean derivative drive.

| Parameter | 200× | 500× |
|---|---:|---:|
| Clock | 400 kHz | 1 MHz |
| Read window relative to rate cycle | 0.900–1.008 T | 0.901–1.0105 T |
| Acquisition duration | 270 ns | 109.5 ns |
| Read switch width relative to bridge | 8× | 16× |
| Hold capacitor per arm | 220 pF | 220 pF |
| Each pump resistor R | 21.759 MΩ | 8.675 MΩ |
| Nominal slope trim | 1.0445 | 1.048 |
| Selected case in CSVs | filtered | phase |

The angle read window is delayed by 0.5 T. Switch and amplifier loading lowered the standalone nominal slope to about 0.951 at the default read-switch size. The selected size and resistor values brought the zero-state probe within 0.03% of unity in the long-window test. These high resistances make leakage, surface contamination and parasitic capacitance important practical limits. Changing speed now requires switching or trimming the readout along with the clock.

Two buffered 1 kΩ / 30 pF poles follow each differential readout. Feed forward 2τS times the normalized derivative to cancel the low-frequency delay of the two poles, with τ = 30 ns. At a signal near the dead band (q = 0.05938, θ = 0.981236, u = −0.8), the angle peak relative to its local tangent fell from **2.20 mV to 19.2 µV** at 200× and **4.39 mV to 28.6 µV** at 500×. These peaks cover the three late clock periods indexed 4–6, using the same run before and after the filter. The first comparison at 500× still shows a 1.03 mV peak after the large startup step. Allow acquisition before enabling the pilot. The CSV preserves this earlier peak separately.

Biased probes add ideal series voltage offsets at the stage outputs so the downstream switches see the designated signal. The TI integrating amplifiers themselves start at zero. These tests do not exercise full DC output swing and common-mode drift over a mission. The readout and core use eight TI amplifiers in total. Clocks, derivative and state interface buffers, differential subtraction, lead summing, filter isolation, reset and pilot remain idealized.

## From seven cycles to the 100 s maneuver

[320 phase runs](timing.csv) · [Pooled comparison](summary.csv) · [192 uncertainty draws](noise.csv) · [Model fit](system_study.py)

The circuit tests above are direct transients. The following numbers are **reduced-model projections**. The solver uses 2,000 updates per model second and retains continuous filter and valve timing. It now follows the state during the finite track window and integrates a linear ramp after release. The delayed pilot receives both portions. Relative to the old instantaneous handoff this exposes the time that the output spends on a flat plateau.

The fit uses the cascade's rate increment at full drive, angle increment at about q = 0.2, full-drive cycle-average read error and an odd cubic through the two biased read errors. The ramp origin is chosen to reproduce the cycle mean. The near-dead-band waveforms are separate checks. The fit assumes a trimmed unit slope after release and omits the detailed shape of switching spikes and filter transients. The reduced model cannot establish whether a brief residual spike causes an additional relay transition.

| RMS opening error over 230 firings | 200× | 500× |
|---|---:|---:|
| Earlier ideal instantaneous ramp | 11.7 µs | 11.7 µs |
| Initial physical readout, 0.80–1.03 T | 205 µs | 220 µs |
| Selected design | 54.9 µs | 70.3 µs |
| Selected design with +1 ns read skew | 102 µs | 180 µs |
| Selected design with +10 ns read skew | 708 µs | 1,277 µs |
| Selected design with +1% ramp slope error | 572 µs | 531 µs |
| Selected design with sampled noise and ratio spread | 74.9 µs | 98.4 µs |

Each nominal RMS pools eight evenly spaced command phases. Individual phase results range from 26–103 µs at 200× and 24–143 µs at 500×. At 500× the 0.900–1.0095 T case gave 189 µs. Shifting both edges by 1 ns and refitting the direct probes gave 70.3 µs. This is a tuning result for one specific maneuver. The 200× unfiltered short window scored 48.6 µs in the mean-based model. I chose the filtered version because the direct measurements show much smaller spikes at the threshold.

The stochastic scenarios use 32 draws per speed and mode with phases cycled evenly. Each stage gets an independent fixed uniform ±25 ppm residual ratio error. The thermal scenario uses the [first-generation packet/reset assumptions](../spread.py) reduced by √2 for differential averaging, plus kT/(2 Ch) read variance at 298.15 K. Threshold locking makes the errors non-additive. Noise, offset and resistor drift in the amplifiers and pumps, random aperture jitter, process corners, real PCB coupling, correlation and long-term common-mode headroom still need characterization. The earlier tuned continuous design achieved 22.2 µs in a full nominal TI simulation. It remains the better-supported choice for accuracy.

## Reproduce locally

Keep OPAx828.LIB in ../../ti/vendor as described in the [TI manifest](../../ti/sources.csv). The short probes are standalone LTspice inputs with that relative include. Plot V(q), V(y), V(rate), V(attitude), V(directy), V(ref5), V(in5), V(sum5) and V(zero5). The separate [200× pilot](pilot_200.cir) and [500× pilot](pilot_500.cir) decks are generated for longer validation and have not been run to completion here. They skip the first 0.99 model seconds of idle time and request about 2,040 clock periods. They can be much slower than the short probes.

Use Python with NumPy 2, SciPy, Matplotlib and the parent C++17 compiler setup. Set LTSPICE_EXE if needed. Run in this directory.

```text
python sweep_bridge.py
python readout.py
python chain.py
python system_study.py
python draw.py
python export.py
python -m unittest -v test_gen2
```

The [generator](bridge.py) caches completed batches under runs/. Per-plate leakage paths and explicit hold reset switches in the cascade keep the floating nodes initialized. Extremely tight trial settings caused solver stalls during development. The reported nominal and refined runs use relative tolerances of 3×10⁻⁵ and 10⁻⁵ and maximum steps T/48 and T/128. The sweep rejects incomplete or tolerance-relaxed results. No raw traces or vendor libraries are included in the portable results.
