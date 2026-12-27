# SKY130 revision 3 · programmable 400 kHz integrator

[Revision 4](rev4/README.md) adds the low-power ladder and deterministic reset, and measures the periodic noise contributions of both 3B and 4.

[Revision 2](../README.md) · [Transistor implementation](hardware.py) · [One stage, revision 3B](cell3b.cir) · [Two stages, revision 3B](rev3b.cir) · [Bench procedure](local.sh)

**Use the sized selector bank in 3B.** It corrects a cold-corner settling problem that was easy to miss at the integrator output. Keep calibration under external control and measure the DAC transfer on each die. At one major carry the nonlinear SKY130 poly model gave a negative step on one of four mismatch samples. A binary search that assumes a monotone DAC can pick the wrong code.

![Power, recovery, cold capacitor-selection settling and DAC reversals](comparison.png)

## Circuit boundary

![Static latch, local driver, positive discharge DAC and switched return divider](circuit.svg)

The programmable cell has 430 MOS instances including its analog core. It keeps revision 2's 1/2,000 update, fully differential OTA, common-mode loop, non-destructive autozero and 6 pF output loads. It adds the following hardware per stage.

* Eight local CMOS driver trees deliver reset and seven periodic phases. A 0.8 µm input inverter drives a 3 µm output inverter and a second path with a 1.25 µm predriver and a 3 µm output inverter. PMOS widths are twice NMOS widths. Every true and complement output drives 18 Ω and 35 fF of estimated wiring in addition to switch gates. The global phase schedule and its 1 ns input edges remain external.
* A write driver and 22 static transmission-gate latches capture 10 DAC bits, nine magnitude bits and a one-hot straight, crossed or parked selection. The bench holds write high through 45 ns, drops it by 47 ns, then inverts all data pins at 95–97 ns while reset is active. [Register checks](registers.csv) verified all bits and all three polarities at 500 ns. Parallel pins, reset sequencing and legal one-hot words come from the bench. Reprogram during reset. There is no interlock for arbitrary live changes.
* Each arm contains all 511 MIM units, grouped 1 through 256 in powers of two using the process multiplier. Eighteen transmission gates per arm connect each segment either to the divider midpoint or to common mode. Three more select the polarity at the pickup. Packed units are 2.5 µm squares. The 3B select PMOS uses low threshold, 0.35 µm length and widths of 1 µm for bits 0–6, 2 µm for bit 7 and 4 µm for bit 8. Parking devices retain standard PMOS. Selected NMOS devices use low threshold.
* Complementary CMOS-driven 10-bit R–2R ladders, six series attenuator sections, a shunt and a 1 pF MIM bypass on each side directly drive the discharge switches. Both ladders terminate at common mode. The raw output is differential and code 512 has a small positive bias. No ideal trim voltage sources remain in the complete cell. Zero-volt sources separately sense clock, latch and DAC rail currents.
* The bench reads differential states, estimates offsets and slopes, chooses the words and applies gain scaling externally. No ADC, autonomous on-chip estimator, phase synthesizer or bias generator is included. Power covers the VDD rail during the whole transient, including startup. External signal sources, phase generation, common-mode reference and measurement equipment are excluded. Layout extraction, noise and silicon yield remain open.

## Complete 3B with nonlinear SKY130 resistors

[32-clock results](physical.csv) · [Circuit generator](hardware.py) · [Paired cold check](cold.csv)

All three successful 32-clock runs met 100 ppm recovery. The hot loaded case left 26 ns to the nominal 450 ns deadline. The timing margin is close to revision 2, while supply power at nominal midscale rises 16.3%. These results include all 54 high-poly resistor instances, transistor drivers and latches.

| Condition | Power, Rev 2 → 3B (µW) | Gain error (ppm) | Recovery error (ppm) | Recovery time (ns) |
|---|---:|---:|---:|---:|
| TT | 177.0 → 205.8 | −179 → −413 | 0.706 → 0.703 | 218.95 → 219.03 |
| Cold RC | 143.3 → 170.7 | −210 → −131 | 0.913 → 0.953 | 294.13 → 295.89 |
| Hot RC | 197.7 → 334.1 | −1347 → −1333 | 57.82 → 58.16 | 423.42 → 423.70 |

The unloaded cold 32-clock run raised solver errors during startup. It is excluded even though ngspice later reported a successful transient operating point. A separate [17-clock comparison](cold.csv) with transient operating-point initialization on 3B gave 0.488 ppm versus 0.560 ppm recovery error, 209 versus 211 ns recovery time and 171.84 versus 143.26 µW. This shorter check passed. The full 32-clock case remains unverified.

### Calibrating the loaded cell

[On-cell code search](inplace.py) · [Validation](loaded.csv) · [Seed 301](physical301.csv) · [Seed 302](physical302.csv) · [Alternate startup](alternate302.csv)

At 400 kHz, the complete nonlinear cell was trained at full scale, reprogrammed and tested at 60% input and 70% hold. The controller estimates the target using the measured bias. It starts with an 8.55 µV/code estimate, measures individual nearby reference voltages with the complete mismatched circuit present, recenters the search once and uses the closest measured voltage. The selected codes were +204/440 and +201/725 (bank/DAC). The final transient references agreed with the code lookup within 0.001 µV. This test used direct transient operating-point initialization for all three measurements on each draw.

| Validation on TT seeds 301 and 302 | Rev 2 ideal trim | 3B physical trim |
|---|---:|---:|
| RMS hold offset, before → after (nV/update) | 698 → 0.79 | 671 → 9.85 |
| RMS drift, before → after (ppm/update) | 0.0325 → 0.0080 | 0.2655 → 0.0245 |
| RMS gain error, before → externally scaled (ppm) | 3377 → 24.6 | 3537 → 21.5 |
| Mean power, before → after (µW) | 174 → 174 | 203 → 254 |

The same two seed numbers and stimulus windows were used. Two draws give a functional comparison only. Residual offset and drift are higher with physical trim, and different random draws across changed device lists can affect the comparison. The mean 3B power after trim is 635 pJ per update per stage. An autonomous controller, measurement noise and reference-supply power would add costs.

**Initialization changes the result.** With automatic gmin/source stepping allowed on seed 302, the nominal training target shifted from 1.829 to 1.494 mV. The resulting +142/686 setting left 153 nV/update of hold offset instead of 9.67. The different codes landed on different initial operating conditions even with the same seed. Treat the short-window estimates as conditional on the reset procedure. An earlier attempt to repeat all four samples with automatic stepping encountered startup errors. Independent follow-up should test explicit power ramps, a longer reset and repeated warm starts before optimizing fine resolution.

## Isolating the individual changes

[Earlier measurements](../corners.csv) · [Clock and bank isolation runs](ablation.csv) · [Initial 3](macro.csv) · [Sized 3B, linearized ladder](sized.csv)

The 32-clock experiment uses a 0.36 V differential range, opposite packets and opposite holds, a 5 ns maximum step and sparse solver. Nominal means TT, 1.8 V and 27 °C. Cold means SS, 1.62 V and −40 °C. Hot means FS, 1.98 V and 125 °C. RC means revision 2's combined interconnect and coupling stress. Only these four cases were rechecked. The pre-sample limit of 100 ppm applies to recovery alone.

| Measurement at bank +146, DAC 512 | Rev 2 | Rev 3 | Sized 3B |
|---|---:|---:|---:|
| TT single-stage supply power (µW) | 176.98 | 205.72 | 205.72 |
| TT unscaled gain error (ppm) | −179 | −428 | −414 |
| TT recovery / packet settling (ns) | 218.95 / 150.80 | 219.03 / 151.26 | 219.03 / 151.26 |
| TT pre-sample error (ppm) | 0.706 | 0.703 | 0.702 |
| Cold pre-sample error (ppm) | 0.557 | 0.498 | 0.498 |
| Cold RC pre-sample error (ppm) | 0.913 | 0.815 | 0.813 |
| Hot RC pre-sample error (ppm) | 57.82 | 58.17 | 58.17 |
| Hot RC recovery (ns) | 423.42 | 423.70 | 423.70 |
| Hot RC power (µW) | 197.68 | 334.00 | 334.00 |

This table isolates transistor and sizing effects with the same linearized ladder in both new columns. Each 0.35 µm poly section uses the installed model's nominal 1112.41 Ω/µm plus 589.99 Ω, TC1 and TC2 and an estimated 0.075 fF/µm load. This approximation omits nonlinear contact and body terms and resistor mismatch. Revision 2 has ideal clock edges, fixed MIM counts and ideal references.

At TT the clock-only change moved gain to −370 ppm and added 1.20 µW. Adding the original switches and latches moved gain to −428 ppm. The DAC added 27.52 µW at midscale and less than 1 ppm further gain change. The reset code underestimates calibrated power for these samples. The hot RC case drew 28.5 µW on the clock rail, 31.7 µW on the latch rail and 76.1 µW on the DAC rail. Static leakage deserves attention.

At TT the far-end TRACK 50% crossing was 266 ps late with 40 ps complementary skew and a 119 ps rise time. The 30, 55 and 100 ns nominal phase gaps stayed above 29.99, 54.95 and 99.96 ns across the four tested conditions. Increasing the lumped wire load to 125 fF on the original bank raised clock power from 1.20 to 2.84 µW and delay to 345 ps. Halving the maximum step at TT changed gain by 0.34 ppm and recovery time by about 2.5 ns. Sub-nanosecond differences in settling time carry little weight.

[Selector step tests](selectors.csv) apply a forced differential midpoint excursion to the two arms, checking selected and parked segments individually. With the original bank, the worst segment at cold retained 23% of a 1.3 mV step at count 146 after 680 ns. Simply swapping to a 1 µm low-threshold PMOS still left 2.4% error at count 511 for a 0.4 mV step. The sized version settled to 1% in 219 ns at 146 and 242 ns at 511. Even the 100 mV stress step at 511 settled in 312 ns. These are forced-node tests, separate from the closed-loop timing measurements.

## Calibration and its limitations

[Matched 17-clock revision 2 bench](baseline.csv) · [Initial switched implementation](calibration.csv) · [Code selection](trim.py)

Four TT mismatch seeds (301–304) were trained on full-scale data, then checked at 60% input and 70% holds, both before and after programming. This short test uses a T/300 maximum step, two increments per polarity and two increments per hold. Revision 2 was rerun with those same windows. Sampling capacitance agreed across each set of repeats. The device lists differ, so common seed numbers do not imply identical transistor mismatch between revisions.

| RMS at validation levels | Rev 2 before → after | Rev 3 before → after |
|---|---:|---:|
| Hold offset (nV/update) | 655 → 8.35 | 427 → 6.04 |
| State-dependent drift (ppm/update) | 0.0283 → 0.0149 | 0.1788 → 0.0211 |
| Scale error with external correction (ppm) | 2473 → 68.5 | 2539 → 38.9 |
| Mean VDD power (µW) | 178 → 178 | 207 → 252 |

These four draws use the original switch bank and linearized resistors. They establish deterministic operation, with a higher residual drift in revision 3. They cannot establish a gain or offset advantage. The nanovolt values assume noiseless observation. The DAC is always powered and different bit patterns draw different currents. The early sign change on a hold in an exploratory 16-clock sequence contaminated a drift estimate. All comparisons here use either 32 clocks or the corrected matching 17-clock sequence.

For normalized opposite packet increments p and n at unit input, gain G = 1000(p − n) and bias B = 0.18(p + n) volts. The next differential reference target is the measured reference plus 2000 B/G. Subtract the measured hold slope from the nominal return coefficient and quantize to a signed bank using the revision 2 divider equation. The external gain correction divides the validation gain by the training gain. Repeating those operations in noisy silicon will require averaging.

[All-code data](dac.csv) sweep the input inverters and output drivers with the latch feedback omitted. The linearized TT range was ±4.156 mV, 8.125 µV per step and 0.033 LSB peak endpoint INL. All seven linearized sweeps were monotone. [Standalone nonlinear PDK checks](spot.csv) instead gave ±4.373 mV at TT and a 22.85 µV major carry. The standalone seed 302 transition went backwards by 26.77 µV. [Searching 33 neighboring codes](remap.csv) on each standalone DAC reduced maximum target error from 60.5 to 3.64 µV. Those are voltage errors on separate DAC instances, not an in-circuit offset result. The seed numbering is local to each netlist.

[Two-clock nonlinear check](nonlinear.csv) reproduced +11.42 µV at nominal midscale in the original cell. Early nonlinear ladder trials produced power-function overflows during Newton startup or timed out. The retained nonlinear tests bypass direct startup using ngspice's operating-point stepping. Full transfer sweeps with nonlinear resistors were not qualified.

[Eight-clock cascade](cascade.csv) uses the original bank and linearized ladders. Reading each stage at its own 0.90 T gave 0.00399815 rate and 8.94252 × 10⁻⁶ angle, compared with 0.00399927 and 8.98642 × 10⁻⁶ for [revision 2](../chain.csv). The ideal pair is 0.004 and 9 × 10⁻⁶. This is a short startup check. The 48-clock 3B deck is supplied for follow-up.

## Reproduction

For the alternate initialization diagnostic run `python3 inplace.py alternate` in the same WSL environment. [Alternate seed 304](alternate304.csv) stayed at DAC 512 and selected bank 197. The main run uses direct transient initialization for the two loaded mismatch checks.

Use the [local SKY130 setup](../../README.md) in WSL. Run `bash local.sh check` for saved-data and topology checks or `bash local.sh run` for the simulation sequence. Each run uses the local ngspice fork and a temporary working directory. The two-stage netlists need a local sky130A link and the parent simulation settings. Run them separately because each writes trace.dat. The [original single](cell3.cir) and [paired](rev3.cir) decks preserve the linearized comparison. The 3B decks include the nonlinear process resistors.
