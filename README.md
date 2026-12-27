# Lunar Landing Research Vehicle attitude control

A Python port of the two single-axis MATLAB/Simulink models from MIT 16.895J, *Engineering Apollo*. [Open the interactive replay](demo.html) in a browser. Select a trace, then click the graph or use the time slider to inspect a sample.

![First ten seconds of simulated normalized attitude](attitude.svg)

## Can two capacitors keep the rockets on time?

[Try the experiment in your browser](https://soumyajitmandal.com/llrv.html#analog) or [open the Python replay](https://soumyajitmandal.com/assets/llrv-demo.html).

The [LTspice reconstruction](analog/README.md) follows Bell’s 1962 analog computer drawings. A separate experiment puts the MIT pilot around a modern pitch circuit. A small phase lag in the feedback loop builds up over 230 thruster firings. At 200×, two lead capacitors reduce the simulated RMS timing error from 3.60 ms to 22.2 µs in vehicle time.

- [Circuit performance, component choices and noise](analog/PERFORMANCE.md)
- [Nonlinear feedback and sensitivity analysis](analog/loop/README.md)
- [Compensation and time scaling](analog/loop/OPTIMIZATION.md)
- [Time-step convergence](analog/loop/MESH.md)
- [TI macromodel results and instructions](analog/loop/ti/README.md)

The Python replay runs independently. The circuit experiments have additional dependencies described in their own guides. The TI libraries are separate downloads from Texas Instruments.

## Source and scope

Kevin R. Duda, Jessica L. Edmonds, Soumyajit Mandal and Jeremie M. Pouly wrote *Human Interfaces and Pilot-Vehicle Interactions of the Lunar-Landing Research Vehicle*, May 16, 2005. See §3.5, pages 40–43, Figures 20–23. Figure 22 shows 100 s of the pilot model. Its saved stop time is 200 s. The rate-only model runs for 10 s. The models use representative gains, normalized variables and one rotational degree of freedom. They omit translation, aerodynamics and touchdown. The reference is the course model, not a flight-qualified simulation.

## License

The 2026 Python port, replay, supporting code and accompanying documentation are available under the [MIT License](LICENSE). The original 2005 course report and Simulink models remain with their authors and are excluded from this distribution.

## Run locally

Python 3.10+ and the standard library suffice. From this directory run

```powershell
python llrv.py --mode rate --output rate-run.csv
python llrv.py --mode pilot --duration 100 --output pilot-run.csv
python llrv.py --duration 15 --pilot-gain 6 --velocity-gain 0.5
python -m unittest -v
python make_demo.py
```

The last command regenerates the self-contained HTML and preview SVG. The browser reads 10 ms samples. The CLI writes every integration step. To change the model directly, import `Parameters` and `simulate` from `llrv.py`. The iterator yields time, target, attitude, rate, stick demand, rate error, filtered error, signed jet command, delayed jet command and normalized rocket output. In rate-only mode the reported angle is an extra diagnostic integral and has no feedback path.

## Mapping the blocks

Line numbers count from the opening Model line in each original text file.

| Stage | With pilot, llrv_attitude_control.mdl | Rate only, llrv_attitude_control_nopilot.mdl |
|---|---|---|
| Unit step at 1 s | Defaults 532–534, block 612–614 | Defaults 490–492, block 567–569 |
| Demand | Controller gain 2, position gain 1, gyro feedback gain 2, reaction delay 0.1 s, dead zone ±0.2 then stick slope 1 and offset 0.2, lines 620–652 and 714–745 | Command gain 1, line 558 and gain default 429 |
| Rate loop | Unit gyro, 0.04 s filter, opposite relays with thresholds ±0.2, lines 636–662 and 754–796 | Lines 575–647 |
| Vehicle | Valve delay 0.04 s, rocket time constant 0.05 s, L/I = 1, two integrators, lines 669–732 and 819 onward | Same inner dynamics and one integrator, lines 589–608 and 670 onward |

The pilot command before the delay is 2 × (target − attitude − 2 × rate). Outside the stick dead zone, the friction offset restores the amount removed by the dead zone at the nominal settings. The rate error is demand minus gyro output. The filter and rocket are unity-DC-gain first-order systems. The net thruster command is +1, 0 or −1. Exactly at the threshold this implementation commands zero.

The Python solver uses a 0.5 ms grid with zero prehistory. It averages the stick law over linearly interpolated pilot inputs, locates relay crossings within each interval, and integrates rocket output, rate and angle analytically over each constant jet segment. The filter uses midpoint forcing. Delays must span at least one step. Durations, delays and step time must align with the grid. Do not assume that a coarse step resolves the switching dynamics.

## Validation

The two original models were run in MATLAB R2025a / Simulink with ode45, maximum step 0.001 s, relative tolerance 1e−7 and absolute tolerance 1e−9. The comparison linearly interpolates the resulting reference trace at every Python sample. All errors below are absolute, in normalized units.

| Output | Window | Max error, 0.5 ms | Max error, 0.25 ms |
|---|---|---:|---:|
| Attitude with pilot | 0–100 s | 0.00026527 | 0.00026493 |
| Rate without pilot | 0–10 s | 0.00000244 | 0.00000244 |

The rate settles near 0.93. Attitude oscillates between about 0.97946 and 1.02054 over the last 50 s. The extra higher-gain run is a sensitivity experiment, not a reported flight or an original reference trace. Regression tests use numerical anchors from the two baseline runs. Results can differ slightly with solver and software versions.

To repeat the full comparison with the original files, run `reference_models('folder containing the two MDL files', 'reference')` from MATLAB in this directory, then `python compare.py reference`. The MATLAB function adds temporary logging in memory and closes each model without saving. The course report and original model files remain in their archive and are not bundled.
