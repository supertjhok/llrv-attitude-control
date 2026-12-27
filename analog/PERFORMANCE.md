# Choosing a clock rate and parts for the Bell pitch channel

**Start at 200× with four OPA189s and two 100 nF integrating capacitors.** The four-second calibration takes 20.008 ms including readout delay. The predicted single-run error budget is 1.440 mV on a 7.1625 V answer, or 12.28 bits. For more margin at lower throughput use 20× and 1 µF, giving 12.57 bits. Both use the same resistor targets. These estimates assume 25 ppm residual gain error per stage after calibration. A commercial part number alone cannot deliver that.

[Open the LTspice example](hardware.cir) · [Run the selector](performance.py) · [Read the historical reconstruction](README.md)

![Time scaling and error budget](speed.png)

## What changes with speed

Let S be simulated seconds per wall-clock second on the analog machine. If model time is t, the hardware clock reads t/S. Each integrator coefficient must increase by S, while purely algebraic gains stay constant. With C shared as the nominal value of two separate feedback capacitors, R5 = 0.4/(S C) and R1 = 1/(0.573 S C). Changing only the stop time solves a different problem.

The benchmark is one pitch torque pulse with zero initial conditions. Drive is 4 V for 500 lb-ft, with 1 ms model-time edges centered at 1 and 2 s. The four outputs are nominally −2, +5, −5 and +7.1625 V at their respective peaks through 4 s. The output scale is 0.2 V/degree. This changes the voltage scale and smooths the calibration edges for modern parts. The target is the 0.573 drawing coefficient. Its rounding alone contributes +73.66 ppm relative to the exact angular conversion. Use 1.8/π and retune R1 when the physical angle is the reference.

The readout is a noiseless buffered one-pole filter with corner B = 100 S Hz. Sample at 4/S + 1/(2πB) seconds with the integrators still running. The last part of this trajectory is a ramp, so one time constant compensates the filter lag. Residual response error remains in the budget. Add actual reset and acquisition time with --overhead-ms. A zero-reference pair requires two cycles. LTspice's elapsed CPU/host time is a separate quantity. For example the 200× deck took 0.130 s in one batch run here.

| S | Solve only | A10, A15 / A5, A1 | C each | Output variance (V²) | RMS (µV) | 3σ range (dB) | With DC floor (dB) | Accuracy (bits) |
|---:|---:|---|---:|---:|---:|---:|---:|---:|
| 1 | 4 s | 189 / 140 | 1 µF | 3.73e−13 | 0.611 | 134.7 | 72.8 | 10.53 |
| 20 | 200 ms | 189 / 189 | 1 µF | 5.68e−13 | 0.754 | 132.9 | 89.6 | 12.57 |
| 200 | 20 ms | 189 / 189 | 100 nF | 5.57e−12 | 2.360 | 123.0 | 89.5 | 12.28 |
| 1,000 | 4 ms | 189 / 189 | 10 nF | 3.83e−11 | 6.189 | 114.6 | 86.5 | 11.18 |
| 10,000 | 400 µs | 828 / 828 | 1 nF | 3.44e−10 | 18.53 | 105.1 | 66.1 | 8.60 |

At fixed resistances, dividing C by S preserves the trajectory. Reset noise then grows as √S. White noise also tends to grow as √S with the scaled bandwidth. Leakage error grows with elapsed bench time relative to insulation time. Bias current acting on C causes a change proportional to I T/C, so a simultaneous reduction of T and C can leave that error unchanged. Finite bandwidth and parasitic delays consume a growing fraction of a model second as S increases.

## Selection procedure

1. Choose the waveform, allowable volts, readout bandwidth, temperature, error goal and elapsed time per reset. The illustrative goal is 12 bits. The selector tests 819 combinations on the default grid, including rejected rows. Each role can use a different type of amplifier.
2. For each speed choose C from the 1, 2.2, 4.7 sequence between 100 pF and 1 µF. Retain R5 from 20 kΩ through 4 MΩ. A10 uses 40 kΩ input and 20 kΩ feedback. A15 uses 20 kΩ for both. Both have 10 pF feedback. All summing nodes have 15 pF lumped input capacitance. The minimum nominal resistive load is 10 kΩ. The insulation model uses 10,000 s in parallel with each integrating capacitor, i.e. 100 GΩ at 100 nF.
3. Reject a design if any ideal stage peak exceeds ±10 V on ±15 V rails or its maximum commanded slope exceeds half the specified slew rate. Include motion through the readout delay. This is a conservative **design window** and a first-pass slope screen. Actual distortion, load current, stability and saturation recovery require measurement. The high end is the smallest allowed drive across all stages times the simulated endpoint gain.
4. Compute finite-time variance and add separate error allowances. Rank by bits at each speed, then choose the fastest passing point with adequate margin. [Single](single.csv), [paired](paired.csv), [noise-only](quietest.csv) and [all candidates](candidates.csv) retain the inputs and results. A row's noise and range columns describe one acquisition. Its zeroed_bits and pair_cycle_s describe two.
5. Check nearby points. The [25× increment scan](threshold.csv) from 200× to 800× gives 12.027 bits at 325× and 11.998 at 350× using OPA189 and 47 nF. Matched zero subtraction gives 12.024 at 750× and 11.997 at 775× using OPA828 and 22 nF. The two last passing solve times including readout are 12.313 and 10.671 ms. Just 1.642 ms of overhead per acquisition erases the paired throughput advantage at those settings. These are grid crossings with very little margin.

### Component data

The following are input assumptions from TI's single-channel data at 25 °C. Noise, slew, unity frequency and gain are typical. Offset and bias use room-temperature maximum magnitudes. The low-frequency column is RMS from 0.1 to 10 Hz. Use the linked electrical tables for package, voltage and loading conditions.

| Amplifier | A₀ dB | Unity MHz | V/µs | nV/√Hz | fA/√Hz | LF nV | Offset µV | Bias pA |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| [OPA140, p. 7](https://www.ti.com/lit/ds/symlink/opa140.pdf#page=7) | 126 | 11 | 20 | 5.1 | 0.8 | 42 | 120 | 10 |
| [OPA189, pp. 9–10](https://www.ti.com/lit/ds/symlink/opa189.pdf#page=9) | 170 | 8 | 20 | 5.2 | 165 | 17 | 3 | 300 |
| [OPA828 DGN, pp. 5–6](https://www.ti.com/lit/ds/symlink/opa828.pdf#page=5) | 130 | 45 | 150 | 4 | 1.2 | 60 | 125 | 5 |

OPA189 uses its unity crossing of 8 MHz for the one-pole approximation. The same table lists 14 MHz gain-bandwidth at high closed-loop gain. OPA140 uses its GBW as a proxy. Some TI tests use ±18 V. OPA828 numbers assume DGN. The D version has different limits.

At **200×**, keep R5 = 20 kΩ, R1 = 87.2600 kΩ and C = 100 nF. Using one type throughout gives 10.28 bits for OPA140, 10.25 for OPA828 and 12.28 for OPA189. The main benefit is smaller offset. A paired zero measurement reverses the preference and yields 12.79 bits with OPA828. At very slow speeds, large input resistances favor low bias current. At high speeds, delays favor high unity frequency.

For a prototype, measure two low-absorption capacitors individually and trim the associated resistors against the actual capacitances. Use stable resistor ratios and characterize the complete gain at operating temperature. For a faster option with some margin, 500× paired uses four OPA828 DGN devices, C = 22 nF, R5 = 36.364 kΩ and R1 = 158.655 kΩ. It takes 16.006 ms before reset overhead and scores 12.32 bits, assuming changes between acquisitions are negligible.

## Noise, range and accuracy

[performance.py](performance.py) uses one pole per amplifier with open-loop gain A₀ and unity frequency fᵤ. It applies Kirchhoff's law to the inverting node, input resistor, feedback network and node capacitance. With h = Cf/(Cf+Cin), the two states are output minus Vminus/h and Vminus/h. Separating charge from the fast voltage avoids subtracting large nearly equal numbers in the slow dynamics.

For state matrix A, noise injection matrix G and one-sided white spectral densities D in squared units/Hz, the endpoint covariance is

~~~text
F = exp(A T)
P(T) = F P(0) Fᵀ + integral from 0 to T of exp(A t) G (D/2) Gᵀ exp(Aᵀ t) dt
~~~

The code computes the integral by a short block exponential and repeated interval doubling. It includes independent kT/C initial reset errors, resistor Johnson currents including leakage, white current and voltage noise. Voltage flicker is fitted as a/f from excess integrated 0.1–10 Hz noise above the white floor. The finite-window Fourier response from reset is integrated over 0.01 Hz–100 MHz. This is a spectral assumption. Current flicker, chopper tones and noise below the cutoff are uncharacterized.

At 200×, RMS contributions in µV are 1.969 resistors, 1.136 amplifier white voltage, 0.352 current, 0.137 flicker and 0.507 reset. Adding variances gives 2.360 µV RMS, or 1.18 × 10⁻⁵ degree RMS. At the output 3σ is 7.08 µV and the high end is 9.993 V. The corresponding drive range is 3.95 µV to 5.58 V for the pulse shape. This is a ratio of peak signal to three times RMS noise. It gives 123.0 dB or 20.43 noise-limited bits. Adding the DC offset and bias allowances to the floor gives 89.5 dB.

For accuracy define E as the absolute deterministic endpoint error plus the propagated maximum offset and bias contributions, the coefficient allowance and 3σ. Effective bits here are log₂(7.1625 V / E), equivalent to half an LSB for a bipolar ±7.1625 V span. This is an endpoint error budget, distinct from sinewave ADC ENOB. The 200× contributions in µV are 389 dynamics, 116 offset, 211 bias, 716 residual gain and 7 noise. The paired metric assumes identical stable DC error and independent noise in the two runs, so it drops the DC terms and uses 3√2 σ. Real low-frequency noise may be correlated.

For residual fractional gain uncertainty ε per stage, the coefficient term is 7.1625 × ((1+ε)⁴−1). Moving from 25 to 1,000 ppm per stage cuts 200× accuracy to 7.93 bits. Shortening the insulation time to 1,000 s moves the best single run from 20× to 200× on the default grid. Widening the readout by 10× increases 20× noise from 0.754 to 1.154 µV with little change in total bits.

## Verification and limits

The [LTspice deck](hardware.cir) uses physical RC networks and an independent transconductance/pole implementation. [check_hardware.py](check_hardware.py) found less than 0.01 µV difference at the nominal endpoint for 1×, 20×, 200×, 325×, 500×, 750× and 10,000×. This checks agreement under the same amplifier assumptions. [Tests](test_performance.py) verify the white-noise factor against kT/C and T³/6, integrate the impulse response independently at 20× and 200×, and check flicker quadrature and screening.

The figures remain predictions for the **open-loop pitch benchmark**. They exclude power, clock and source noise, ADC loading and conversion, reset charge injection, reference drift, dielectric memory, nonlinear distortion, board leakage beyond the assumed insulation, extra op-amp poles and part-to-part distribution. The exercise does not establish accuracy for a relay switching event, the full vehicle or the historical REAC. Those require their own runs. On a bench, first measure repeated zero and driven endpoints at 20× and 200×, compare mean and variance, sweep amplitude through the linear window and repeat at temperature before freezing the parts.

### Reproduce or change assumptions

From this directory in PowerShell, use a separate folder for alternate sweeps.

~~~powershell
python performance.py
python performance.py --scales (200..800 | Where-Object { $_ % 25 -eq 0 }) --folder runs/threshold
python performance.py --ppm 1000 --folder runs/untrimmed
python performance.py --leakage 1000 --folder runs/leaky
python performance.py --bw 1000 --folder runs/wide
python performance.py --bits 12 --overhead-ms 2 --scales 20 200 325 500 750 --folder runs/custom
python check_hardware.py
python -m unittest -v test_performance
~~~

Edit S and Cint together in hardware.cir. For OPA828 set aSum and aInt to 130 and fSum and fInt to 45Meg. The deck provides nominal transients. The finite-run noise model and component screening live in Python.
