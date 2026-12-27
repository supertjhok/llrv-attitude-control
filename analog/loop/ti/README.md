# Phase compensation with TI op amps

[Interactive circuit and clock selector](circuit.html) · [Schematic at 200×](circuit.svg) · [Uncertainty, parasitics and noise](UNCERTAINTY.md)

**At 200× with four OPA189s, use 9.3 pF across the A10 input resistor and 20.2 pF across the A15 input resistor as starting values.** The earlier 12.5 and 28 pF pair overcompensates this implementation. The new pair reduces RMS opening error by a factor of 57 relative to that pair and 162 relative to no lead. These are effective capacitances including strays. Keep the 10 pF feedback capacitors.

[Retuned LTspice deck](tuned_200.cir) · [Earlier values](original_200.cir) · [No lead](bare_200.cir) · [Ideal reference](ref_200.cir) · [Per-firing data](events.csv) · [All transients](closed_loop.csv) · [AC results](phase.csv)

![Firing shifts, pulse-width errors and loaded phase delays](ti_results.png)

## The 200× experiment

The MIT pitch command runs for 100 model seconds in 0.5 bench seconds. Positive timing errors mean late. Results use the 125 µs maximum model step and 0.02 µs event time limit. Angle and pitch rate are compared at equal times.

| Input capacitors (pF) | Opening 230 (model ms) | Opening RMS (model ms) | Width RMS (model µs) | Attitude RMS (°) | Rate RMS (°/model s) |
|---|---:|---:|---:|---:|---:|
| 0 / 0 | +6.23935 | 3.60336 | 27.91 | 0.002216 | 0.01623 |
| 12.5 / 28.0 | −2.20028 | 1.26935 | 10.78 | 0.000781 | 0.005720 |
| 9.3 / 20.2 | −0.03984 | 0.02219 | 0.94 | 0.0000175 | 0.000101 |

The retuned error at firing 230 corresponds to **199 ns early on the bench**. This is accumulated error over the maneuver. The first opening changes by less than 0.02 model µs. The almost linear drift shows how a small change in cycle length builds up. The earlier [single-pole calculation](../MESH.md) predicted only 13.8 model µs early with the old capacitors. Its prediction for the *change* produced by adding those capacitors was excellent, 8.43945 ms versus 8.43962 ms here. Its estimate of the uncompensated lag was too large.

### Why the correction changes

Use the [earlier balanced designs](../designs.csv) at each speed S, including the original resistor values, integrating capacitors and amplifier allocation. Sweep the complete four-stage plant with an AC source replacing the controller. Divide the rate and angle transfers by the ideal S/(jω) and (S/(jω))² respectively, accounting for the 1.6 V input scale. For either normalized transfer H, define phase delay as −arg(H)/ω. The ratio of the normalized angle and rate responses gives the incremental lag in the second pair. This is a frequency-specific phase measurement.

The old 8 MHz approximation gives 33.2 ns + 2.5/(2π · 8 MHz) ≈ 82.94 ns in the rate path. The loaded TI model gives **61.41 ns** at the 232.4 Hz bench oscillation. The old input network adds 6.64 kΩ × 12.5 pF = 83 ns of lead. That explains the direction and size of the overshoot. Equating the TI result to the same formula would give about 14.1 MHz locally. That number is an equivalent fit for this path, not a new device specification.

[phase.py](phase.py) measures residual delays with the old values at 5S Hz clipped to 1–25 kHz to reduce sensitivity to low-frequency leakage and higher poles. Add the rate residual divided by Ri10 to Ci10, and the incremental angle residual divided by Ri15 to Ci15. Round to 0.1 pF and rerun the AC and transient analyses. At 200× the two corrections are −21.56 ns / 6.64 kΩ and −25.92 ns / 3.32 kΩ. No firing times enter the fit.

| Four identical op amps, 200× | Earlier → adjusted input pF | Rate delay, bare → earlier → adjusted (ns) | Total angle delay, bare → earlier → adjusted (ns) |
|---|---|---|---|
| OPA140 | 10.4 / 23.1 → 10.6 / 23.7 | 70.36 → 1.31 → −0.02 | 148.93 → 3.19 → −0.13 |
| OPA189 | 12.5 / 28 → 9.3 / 20.2 | 61.41 → −21.59 → −0.34 | 128.48 → −47.48 → −0.34 |
| OPA828 | 6.3 / 13.2 unchanged | 41.96 → 0.13 → 0.13 | 85.70 → 0.04 → 0.04 |

The alternative 200× boards use the same passives as the OPA189 board apart from the leads. Their starting values come from the same [one-pole formula](../OPTIMIZATION.md). The adjusted OPA189 still has approximately −5.6 ppm rate and −6.9 ppm angle magnitude error at 232.4 Hz. Phase correction alone cannot remove gain error, bias, leakage or frequency dependence.

## Time scaling

![RMS errors over the full speed sweep](speed.png)

The speed plot uses a common 1,000 µs maximum step and 0.2 µs tripdt in **model time**. The switch to an OPA828 rate pair at 2,000× is a design change. At 1× and 2× the last integrator uses OPA140. All other stages use OPA189. The AC panels above start at 10× so leakage at low frequency does not obscure the faster designs. At 1× the uncompensated rate path already leads by the phase equivalent of 1.65 µs. A positive lead capacitor makes matters worse there. At 5,000× and 10,000× the uncompensated 230th opening slips into the extra two-second guard. It is included in the indexed comparison. The openings column counts only events before 100 s.

### Four speeds with the same finer settings

These rows use a 250 µs maximum model step and 0.02 µs tripdt. Opening RMS is in model milliseconds. Divide by S for bench milliseconds.

| S | Bench time | Adjusted pF | Bare RMS | Earlier RMS | Adjusted RMS | Adjusted angle RMS (°) |
|---:|---:|---:|---:|---:|---:|---:|
| 100 | 1 s | 9.3 / 20.2 | 1.7995 | 0.6360 | 0.01283 | 0.0000225 |
| 200 | 500 ms | 9.3 / 20.2 | 3.6024 | 1.2700 | 0.02204 | 0.0000174 |
| 1,000 | 100 ms | 9.2 / 16.6 | 18.041 | 6.3108 | 0.11817 | 0.0000723 |
| 5,000 | 20 ms | 6.3 / 19.2 | 61.647 | 0.4004 | 0.31542 | 0.0002190 |

At 1,000× the coarse run understated the adjusted RMS by almost eightfold. At 5,000× the original OPA828 rate pair already has the right lead. Retuning the angle pair lowers RMS opening error by 21% but raises attitude RMS by about 7.5% from 0.000204°. Choose the earlier 28 pF at A15 if attitude matters more here. At the slow end the screening runs favor omitting the lead capacitors at 1–5×. Those cases have only the coarse check.

### Changing just the amplifier family at 200×

| Adjusted board | Opening RMS (model µs) | Width RMS (model µs) | Attitude RMS (°) |
|---|---:|---:|---:|
| OPA140 | 11.66 | 7.97 | 0.000246 |
| OPA189 | 22.04 | 0.96 | 0.0000174 |
| OPA828 | 9.09 | 13.45 | 0.000410 |

These three runs also share the 250 µs settings. The opening differences are small enough to treat the ranking cautiously. The OPA189 has a clear advantage in nominal attitude and pulse width here. The OPA140 and OPA828 alternatives have larger initial offsets. An all-OPA828 board gives the same capacitors under either prescription.

## Numerical checks

| Maximum step / tripdt (model µs) | Bare 230 (ms) | Earlier 230 (ms) | Adjusted 230 (ms) |
|---|---:|---:|---:|
| 1000 / 0.2 | +6.16772 | −2.27840 | −0.10454 |
| 500 / 0.2 | +6.27856 | −2.16916 | −0.00510 |
| 250 / 0.02 | +6.23783 | −2.20133 | −0.03944 |
| 125 / 0.02 | +6.23935 | −2.20028 | −0.03984 |

The last two adjusted results differ by 0.39 model µs. The finest ideal result is 99.9515221 s versus 99.9515253 s in the independent [32 kHz fixed-step reference](../mesh_reference.csv). The coarse sweep is useful for screening. Differences of tens of model µs on it need refinement.

Each transient uses LTspice 26.0.1 with Gear integration, reltol 10⁻⁴, uncompressed double precision, ±15 V rails and 25 °C. A run with stricter trapezoidal settings stalled near a relay transition. Each reference uses ideal integrators with the same pilot, actuator, step cap and tripdt. The adaptive internal time points can differ. Reset switches close across the capacitors at DC, then release at startup. Direct Newton initialization produced nonphysical voltages at 50× and 100× in preliminary runs. The final low-speed decks through 100× start with Gmin stepping. [report.py](report.py) rejects implausible initial voltages, out-of-range outputs and incorrect event sequences. It interpolates the delayed valve midpoints, checks 460 transitions by direction, compares 230 openings and the first 229 widths, and samples the trajectories every 5 model ms.

## Scope and local reproduction

These are deterministic, nominal vendor-model simulations. The pilot, valves, filters, reset and interface sources remain idealized. The vendor inputs already model input impedances, so the lumped 15 pF input placeholder was removed. No separate board parasitic was assumed. The [previous tolerance and noise study](../OPTIMIZATION.md) remains separate. The new data do not establish production accuracy, chopper ripple, capacitor tolerances or measured hardware behavior. Even 0.1 pF at A10 is 0.664 ns of lead at 200×, larger than the residual rate delay. Allow adjustment on a prototype.

The [model manifest](sources.csv) records TI archive links, header versions, dates and SHA-256 hashes. Unmodified vendor libraries, archives and raw simulator output stay in the ignored vendor and work directories. The ideal deck runs on its own. For the three OPA189 decks, extract OPAx189.LIB from [TI’s SBOMAE9 archive](https://www.ti.com/lit/zip/SBOMAE9) into a vendor subfolder beside the decks. To regenerate, use the parent Python environment with NumPy, SciPy and Matplotlib, create vendor, save the three TI downloads as SBOM493.zip, SBOMAE9.zip and SBOMAJ0.zip there and set LTSPICE_EXE if needed. Run in this folder.

~~~powershell
python macro.py
python experiment.py --ac --cases 1 2 5 10 20 50 100 200 500 1000 2000 5000 10000 200_140 200_828
python experiment.py --cases 200 --step 500
python experiment.py --cases 100 200 1000 5000 --step 250 --trip 0.02
python -c "from experiment import transient; [transient(200,m,'tuned',250,.02) for m in ('140','828')]"
python experiment.py --cases 200 --step 125 --trip 0.02
python report.py
python verify.py
python chart.py
~~~

The driver caches completed matching decks. Use a fresh work directory if changing simulator or library versions. The time scale sets component values as well as timing. Regenerate the deck when changing speed.
