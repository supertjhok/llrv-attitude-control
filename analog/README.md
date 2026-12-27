# Bell's analog computer for the LLRV

Start with [the editable pitch patch](pitch.asc), [the closed loop](closed_loop.asc) or [the component and speed study](PERFORMANCE.md). For the latest results see [phase compensation with TI op amps](loop/ti/README.md). The modern circuit uses its own scaling.

See the [nonlinear firing and uncertainty study](loop/README.md) and [analytic sensitivities](loop/SENSITIVITY.md) for the modern pitch hardware under feedback.

![MIT comparison](comparison.png)

## What the original drawings establish

Bell Aerosystems, *Feasibility Study for a Lunar Landing Flight Research Vehicle*, report 7161-950001, March 8, 1962. See also [NASA’s reference to the report](https://ntrs.nasa.gov/api/citations/19660030246/downloads/19660030246.pdf#page=43). In the Bell report, §IV.F, pp. 118–120 describes the Reeves REAC simulation. Table IV-3 (p. 123) gives the equations. Table IV-4 (pp. 124–125) gives potentiometer settings. Figure IV-39 (pp. 126 and 126a, PDF leaves 138–139) gives the two patch sheets. The drawing footers in this scan read 7161-953001. The scan remains outside the repository.

This is a functional reconstruction of a feasibility study. The sheets identify signal flow, amplifier assignments, scaling and coefficients. The resistors, capacitors, ideal buffers and open-loop gain of 10⁸ in [reac.lib](reac.lib) are implementation choices. Physical REAC amplifiers, wiring, drift, servos, resets and instrumentation would require further records to reproduce.

The [2005 MIT project](../README.md) supplies a separate single-axis control experiment. Its pilot, dead zones, delays, filters and jet logic are in [mit.lib](mit.lib). Adding that feedback to Bell's pitch path is a way to test our Python port against a circuit solver. The two studies represent different dates and configurations.

## Read the patch

| Computer 2 | Calibration signal | Implementation |
|---|---|---|
| Trk116 → A10 | 10 V demand gives 500 lb-ft, A10 gives −5 V | P10 = .05, followed by gain −10 |
| A10 → A5 | 50 V per rad/s | Inverting integrator, coefficient 10 P13 |
| A5 → A15 | Negative scaled rate at zero roll | Unity inverter |
| A15 → A1 / Trk106 | 0.5 V per degree | Inverting integrator, coefficient P4 |

The 10 V demand follows from the marked moment tap and P10. The selected inertia is 2,000 slug ft². The equivalent resistances in the editable sheets fold the potentiometers into the input resistors. [pulse.cir](pulse.cir) also exercises the buffered cells with a one-second positive torque pulse starting at 1 s and 1 µs edges.

The drawing and table leave a consequential choice. The equation 500/2000 gives P13 = 0.25, while the nominal column prints 0.265. The angle scale implies P4 = 1.8/π, rounded to 0.573 on the drawing, with 0.577 in the table. Both interpretations are available. At 4 s the calibration produces 12.5000 V at A5 and 17.90624 V at A1. The printed pair gives 13.2500 V and 19.11311 V. The 6% rate change is independent of the angle conversion.

## Compare the models

[closed_loop.asc](closed_loop.asc) defaults to the matched gains, mode 1 for the 100 s pilot, or mode 0 for a direct 10 s rate demand. [pilot.cir](pilot.cir) defaults to the rounded drawing. Set P10 to .02 for 200 lb-ft peak. One normalized unit is 0.1 rad or 0.1 rad/s. Probe V(attitude) and V(rate). The controller includes 100 ms reaction delay, 40 ms filtering, 40 ms valve delay and 50 ms rocket lag. Coefficients in these files use real time.

| Comparison with [llrv.py](../llrv.py) | Peak absolute rate difference, direct | Peak absolute attitude difference, pilot |
|---|---:|---:|
| Matched P13 and P4 | 1.24 × 10⁻⁶ | 7.23 × 10⁻⁵ |
| Matched, step limit halved to 250 µs | 1.29 × 10⁻⁶ | 6.54 × 10⁻⁵ |
| Drawing | 1.24 × 10⁻⁶ | 3.22 × 10⁻⁵ |
| Printed settings | 0.0502 | 0.0104 |
| Editable sheet, matched | 6.96 × 10⁻⁷ | 7.31 × 10⁻⁵ |

The matched pilot RMS difference is 2.84 × 10⁻⁵. The normalized response keeps cycling between about 0.97946 and 1.02054 in the second half. A fixed simulation horizon is meaningful here. A universal time to settle to arbitrary precision would be misleading. Switching times affect these differences, so the slight advantage of one rounded coefficient in one run does not establish its historical correctness.

## Six degrees of freedom

[bell.cir](bell.cir) exercises both sheets using three synthetic overlapping torque doublets over 6 s. It starts from rest with equal inertias, zero static margin and damping, 3,000 lb weight, 2,500 lb jet thrust and 500 lb lift. Inertia differences vanish. Gravity and jet thrust leave 500 lb at hover. Use 10/93 for the force-to-acceleration scaling and 0.5 for the residual weight. The Z tap uses Table IV-4's Z/20. The sheet's Z/40 can be tried with a final coefficient of .025 and a matching output conversion.

Ideal algebraic resolver functions and a solved yaw feedback relation stand in for rotating hardware. The roll path retains the P6 approximation sin(θ) ≈ .035 × θ(deg)/2. [compare_spice.py](compare_spice.py) integrates both this approximation and the exact kinematics independently with DOP853. Across all coordinates the maximum position difference is 2.84 × 10⁻⁶ ft relative to the patch and 9.19 × 10⁻⁴ ft relative to Table IV-3. These are consistency checks for this input. No flight trajectory was used.

![Six-axis check](six-axis.png)

## Reproduce locally

From this directory on Windows with LTspice installed, Python, NumPy 2+, SciPy and Matplotlib, run

~~~powershell
python compare_spice.py
python performance.py
python check_hardware.py
python -m unittest -v test_performance
~~~

Set LTSPICE_EXE to the executable path if the default ADI installation is elsewhere. [results.json](results.json) holds the reference errors. The comparison writes scratch simulations and rate, pilot and six-axis samples into runs/. The host's LTspice 26.0.1 occasionally exited with a Windows heap or access fault on long transients. The batch driver allows one retry for those codes and checks the process, raw length, times, finite samples and log. Use a completed run. A partial waveform left by a failed process is unreliable.

The [modern pitch deck](hardware.cir) and [time scaling study](PERFORMANCE.md) use a separate ±15 V realization. The bit estimates apply only to that experiment.
