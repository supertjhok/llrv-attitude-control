# SKY130 revision 2 · 400 kHz switched-capacitor integrator

[Revision 3 adds clock drivers, calibration registers, a switched MIM bank and a differential reference DAC](rev3/README.md).

[Two-stage circuit](rev2.cir) · [Sampled noise deck](noise.cir) · [Previous balanced design](../README.md) · [Design generator](design.py) · [Selected settings](final.py)

**Use revision 2 for the next layout study.** It keeps the 1/2,000 update and non-destructive autozero architecture. It passes the 100 ppm recovery test at all 45 standard process, voltage and temperature combinations and all 45 with combined wiring stress. The main costs are higher broadband noise and more offset before calibration. The target applies to return-sampling recovery only. Gain, long-term drift and offset have separate error budgets.

![PVT comparison, offset checks and noise convergence](revision.png)

## Circuit changes

* Use the PDK's `sky130_fd_pr__nfet_01v8_lvt` on the transmission gates for packet sampling and transfer, TRACK, CLAMP, autozero and charge return. Double both n- and p-device widths there. PMOS stays standard threshold and both channels retain 0.15 µm length. Startup/reset devices stay unchanged. No boosted voltage is needed.
* Reduce each output MIM from 10 to 6 pF. Keep the OTA at 20 µA reference current. Release NULL at 0.286 T and CLAMP at 0.298 T. Reconnect TRACK at 0.320 T, leaving 450 ns before the 0.500 T bottom-plate edge. Earlier release experiments showed that allowing more settling time by cutting autozero too short worsened retention. The chosen gaps are 30 and 55 ns. The second stage is shifted by 0.5 T.
* Keep 2,000 matched 5 µm feedback units per arm. Replace the return divider shunt with a counted bank of 2.5 µm MIM units. Give the two discharge references independent DC trim inputs. Each netlist uses actual process capacitor models for all functional capacitors. The separate wire stress elements are ideal.

The [first comparison](selection.csv) at SS, 1.62 V and −40 °C left 3.09% gain error with low-threshold packet devices alone and 35.36% with only the autozero path changed. Changing both brought it to 0.108% before sizing. [Sizing](refine.csv), [selective PMOS substitutions](selective.csv) and a [coarse noise comparison](noise_screen.csv) guided the final choice. Wider switches with standard PMOS restored the cold transfer without increasing the OTA current. The coarse noise ranking was checked again below.

## Transient evidence

[94 corner runs](corners.csv) · [Matched previous-design controls](controls.csv) · [Step refinement](steps.csv) · [Two-stage trajectories](chain.csv)

| Quantity | Balanced | Revision 2 |
|---|---:|---:|
| SS, 1.62 V, −40 °C gain error | −37.239% | −0.0214% |
| Same point with combined wiring | −49.091% | about −0.021% |
| Hot FS, 1.98 V, combined wiring, pre-sample error | 3,310 ppm | 57.8 ppm |
| Nominal recovery time | 327 ns | 219 ns |
| Nominal packet settling time | 216 ns | 151 ns |
| Nominal single-cell VDD power | 177.0 µW | 177.0 µW |
| Nominal two-stage capacitor plates | 0.2410 mm² | 0.2322 mm² active |

These paired single-cell measurements use a T/500 maximum step and the same sparse settings. [Measurement code](../screen.py) uses bipolar input and opposite full-scale holds over 32 clocks. Packet settling uses ±1% of one increment. Recovery uses ±100 ppm full scale about the previous read through 0.499 T. Across TT, SS, FF, SF and FS at 1.62, 1.80 and 1.98 V and −40, 27 and 125 °C the largest pre-sample error with nominal wiring was 3.36 ppm. Four separate passive corners at nominal voltage and temperature also passed. The voltage and temperature ranges are stress assumptions.

The combined case uses 25 fF at each sampler plate, 30 Ω routing, 1 pF at each summing node, 2 pF at each output, 2/1.8 fF side-dependent TRACK coupling and a 0.1 fF bridge across each return divider. The largest loaded gain error was 0.135%. At the limiting hot FS point, refining to T/2,000 gave 59.8 ppm recovery error and 425 ns recovery time, about 25 ns margin. Two tighter-tolerance KLU checks on loaded cells stopped on small timesteps inside the feedback MIM model. Both completed with the sparse solver through T/2,000. Separate KLU checks with relaxed charge tolerance at T/1,000 reproduced the hot and cold loaded recovery errors within 0.03 ppm of the matched sparse runs. The failed rows remain visible.

An independent 48-clock cascade with unit drive at TT ended at 0.02399571 rate and 0.000293873 angle, versus 0.024 and 0.000294 ideal. Two-stage core power was 353.9 µW. The loaded hot point ended at 0.02396344 and 0.000291685. Ideal clock drivers and trim/reference generation are outside the power measurement. The wider switches will load the real clock drivers. The physical area with all 511 trim units present would be about 0.2414 mm² of plates before spacing, routing, dummies and switches.

## Offset, gain and signed return calibration

[64 mismatch draws](draws.csv) · [One-pass algorithm](calibrate.py) · [Independent level checks](calibration.csv)

All 64 TT mismatch draws recovered within 5.11 ppm. Raw gain standard deviation was 0.389%. Hold offset standard deviation increased from 0.408 to 0.609 µV/update. Untrimmed signed drift ranged from −2.44 to +1.94 ppm/update across the two PVT grids. A positive value indicates growth. These measurements motivate three separate adjustments.

1. Estimate gain and bias from the difference and mean of opposite packets. Set the differential discharge reference to measured bias × 2,000 / gain, quantized to 10 µV steps within a signed 10-bit range.
2. Estimate the slope of zero-input drift from opposite holds. Subtract it from the nominal return coefficient and set the bank count. With each tap equal to Ct, the shunt equal to N Ct and feedback Cf, the coefficient magnitude is Ct / [(N+2) Cf]. The default N of 146 gives +0.896 ppm. Counts 14 through 511 cover about 8.29 to 0.259 ppm. Cross the pickoff connections to reverse sign, or tie both pickups to common mode for zero. Some near-zero settings therefore have appreciable quantization error.
3. Divide the measured gain at the validation level by the full-scale gain estimate to predict residual scale error. This is an external correction. The analog gain spread remains in the core.

For the first 24 numbered draws the algorithm used full-scale data and tested the same devices at 60% input and 70% hold. Across these draws RMS hold offset fell from 0.758 µV to 0.00244 µV per update, RMS drift from 0.0351 to 0.0175 ppm/update and RMS gain error after external scaling from 2,713 to 17 ppm. Ten additional corner/loading checks gave up to 0.172 ppm/update residual drift. Treat the nanovolt residuals as a deterministic simulation floor. This experiment assumes noiseless estimation and ideal DC references. It changes actual grouped MIM counts and connections between runs. The selector switches, DAC, readout and calibration controller still need circuit implementations. The short hold tests cannot establish long-term accuracy.

## Noise trade-off

[2,560 and 5,120 phases](noise.csv) · [10,240 phases](resolve.csv) · [Periodic noise analysis](noise.py) · [Native sweep](native.csv)

| Nominal differential RMS at 0.90 T | Balanced | Revision 2 |
|---|---:|---:|
| 1.96–19.6 Hz | 42.52 µV | 42.06 µV |
| 19.6 Hz–196 kHz | 82.07 µV | 87.55 µV |
| 1.96 Hz–196 kHz | 92.43 µV | 97.13 µV |

The comparison uses a single actual-MIM cell at zero drive, driven PSS, phase-dependent device spectra and the [time-domain periodic adjoint](../../../timegrid.py). Integration uses eight log intervals per decade. The last phase doubling changed revised low-band RMS by 5.5%, larger than the 1.1% difference between designs. There is no credible low-band win. Broadband RMS rose about 5.1%. TRACK noise fell from 35.7 to 25.6 µV across the band while input flicker rose from 51.2 to 54.6 µV. The new nominal coupled transient was checked directly. Coupled cross-spectra and flight timing have not been re-estimated for this revision.

The portable noise deck exercises the separate local ngspice acceleration at 13 sidebands. The native sweep is a functional test. Its low-frequency PSD still depends strongly on sideband truncation and does not supply the estimates in the table.

## Reproduction

Run `bash local.sh check` in WSL for stored-result tests or `bash local.sh run` to regenerate. Use the [parent setup](../README.md), including the local SKY130A installation. For a rebuilt accelerated executable set `FAST_NGSPICE` to the full binary path. The pinned diagnostic binary supplies the orbit data. Regenerate caches after changing binaries or process libraries. The two portable netlists need the local sky130A link and parent .spiceinit and should run in separate working directories.
