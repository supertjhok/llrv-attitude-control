# Sensitivity of pitch and valve timing

[Back to the experiment](README.md) · [Implementation](derivatives.py) · [Linear derivatives](linear_sensitivity.csv) · [Closed-loop derivatives](loop_sensitivity.csv) · [Each firing](pulse_sensitivity.csv) · [Variance check](variance_check.csv)

## Which component matters?

In the **200× OPA189, 20 kΩ** design, a 25 ppm increase in either A15 or A1 stage gain delays opening 230 by 0.109 model ms to first order. A 25 ppm increase in A10 or A5 advances it by 0.019 ms. Under the chosen independent uniform draws, the two angle-path gains account for **95.6% of the variance in the last opening time due to static spread**. A1 bias current accounts for **78.2% of time-averaged attitude variance due to static spread**. These percentages exclude random noise and the fixed lag from the amplifier network.

For this design, calibrate A15 and A1 together for repeatable timing and minimize A1 summing-node error current for repeatable attitude. Reducing Rsum addresses a separate problem, mean delay. An increase of 1% in both inverter resistor pairs at fixed ratios adds about 0.203 model ms to opening 230. The corresponding 1% change in S, with the two integrating resistors retimed, adds about 0.253 ms at this operating point. Substantial changes should be simulated again.

## Linear circuit

For an inverting stage write G = 1/Ri, Y = 1/Rf + s Cf, A = A₀/(1 + s A₀/ωᵤ) and D = Y + (G + Y + s Cin)/A. Kirchhoff's law at the summing node gives

~~~text
H(s) = −G/D
∂ ln H / ∂ ln p = (∂G / ∂ ln p)/G − (∂D / ∂ ln p)/D
~~~

For example the sensitivity to Cf at fixed Rf is −s Cf (1 + 1/A)/D. The sensitivities add for a cascade of buffered stages. The ideal pair of integrators gives −1 sensitivity to each integrating capacitance, so 25 ppm of excess capacitance gives about −25 ppm of endpoint error, assuming fixed input resistance and matched timing.

For a finite pulse, use model-time state equations. Let x be the state and z = ∂x/∂ln p. In the following, a subscript p denotes a logarithmic derivative. The state matrix M includes the scaling of physical rates by 1/S.

~~~text
x' = M x + b u
z' = M z + M_p x + b_p u
~~~

Integrating this block system gives the sensitivity directly. The open-loop calculation includes the four amplifiers, readout filter and true ramp edges of the [4 s calibration](../PERFORMANCE.md). The input and its slope are extra states on each piecewise-linear segment. Initial conditions are zero. None of these derivatives require differencing nearby output traces.

[linear_sensitivity.csv](linear_sensitivity.csv) lists 22 directions at seven designs. Each stage has independent Ri, Rf, Cf, DC gain and unity frequency. For the two integrators, Rf means leakage resistance. Each individual perturbation holds all other physical parameters fixed. Rsum scales both resistors on both inverters. S retimes both integrating resistors at fixed C, with the excitation, observation and readout bandwidth scaled consistently. The derivative is local to a fixed capacitor choice. Do not differentiate through a part substitution.

For the 200× OPA189 calibration the endpoint is 7.162111 V. The relative sensitivities to A5.Cf and A1.Cf are −0.999989 and −0.999997. The relative Rsum sensitivity is only −0.0000320 because the gain ratios stay fixed. All 154 analytic derivatives agreed with independent symmetric logarithmic perturbations of ±0.0001 to within 1.2 × 10⁻⁸ V per unit log change.

## Closing the loop

Between switches the same tangent equations apply. For a transversal crossing of a threshold g(x,t,p) = 0, implicit differentiation gives the event-time sensitivity

~~~text
dt_event / dln p = −(g_x z⁻ + g_p) / (g_t + g_x f⁻)
~~~

Here f⁻ is the vector field just before the switch. At fixed observation time a continuous state with a changing vector field has the correction (f⁻ − f⁺) dt_event/dln p. The denominator explains why a nearly grazing crossing can be much less predictable than the surrounding trajectory.

The code differentiates the actual sampled simulator. For the crossing of threshold L between filtered values a and b, its fractional time r and derivative are

~~~text
r = (L − a)/(b − a)
r_p = (L_p − a_p − r (b_p − a_p))/(b − a)
~~~

The delayed valve inherits this fraction. Its contribution to the remaining plant interval is a step response at (1 − r) Δt. Differentiating the remaining time supplies the switching correction. [pilot.cpp](pilot.cpp) uses forward-mode dual numbers through the stick integration, delay buffers, filter, crossing interpolation and fractional pulse response. [derivatives.py](derivatives.py) computes the matrix and pulse table derivatives with augmented linear systems. Thresholds and transport delays are held fixed in model time.

This result is local to an unchanged event sequence and active interpolation branches. Near a grazing event, coincident edges, or a change in firing count, the derivative may be undefined or a poor guide. A grid crossing can also change the active interpolation branch. The finite-difference checks use small perturbations to remain on one branch. The Monte Carlo comparison tests finite perturbations.

## Predicting variance

For a sensitivity row J and a covariance matrix Σ, the first-order variance is J Σ Jᵀ. The 12 static directions are four 25 ppm residual gains, four input offsets and four bias currents. A normalized ±1 uniform contributes variance 1/3. Thus each independent contribution is the square of the tabulated one-limit change divided by three. For a pulse width, subtract the opening derivative from the closing derivative **before** squaring. This keeps the covariance of the two edges. Common drift can largely cancel from the width.

| S | Four amplifiers | Predicted last-opening SD | Monte Carlo SD | RMS prediction residual across 230 openings |
|---:|---|---:|---:|---:|
| 1 | OPA189 | 0.1645 ms | 0.1756 ms | 6.45 µs |
| 20 | OPA189 | 0.0931 ms | 0.0900 ms | 0.96 µs |
| 200 | OPA189 | 0.0907 ms | 0.0904 ms | 0.27 µs |
| 200 | OPA140 | 0.2495 ms | 0.2715 ms | 10.92 µs |
| 200 | OPA828 | 0.2669 ms | 0.2814 ms | 3.56 µs |
| 1,000 | OPA828 | 0.2717 ms | 0.2812 ms | 7.71 µs |

All times are in model units. SD compares the analytic population prediction with the 64-run static-spread ensemble. The residual instead uses the **same parameter draws** in both the linear predictor and nonlinear simulator and subtracts their opening shifts relative to nominal hardware. This removes sampling error from the comparison. The residual measures internal consistency of the sampled model. It does not establish absolute timing resolution at that level on hardware.

The [pulse file](pulse_sensitivity.csv) contains one row per design and opening. Columns beginning dt_ms_ are signed derivatives of opening time in model milliseconds. Gain columns use +25 ppm, Vos and Ib use a positive data-sheet magnitude, and physical parameters use a unit change in ln p. Multiply the latter by 0.01 for a first-order 1% estimate. In [loop_sensitivity.csv](loop_sensitivity.csv) the angle and rate columns are RMS norms of trajectory derivatives, while the firing columns preserve signs. The [full stochastic runs](summary.csv) also include reset, thermal and flicker noise. Those extra sources are excluded from this static covariance check.
