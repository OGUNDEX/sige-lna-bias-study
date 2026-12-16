# Contributions, sources and scope

## Experiment and interpretation

Israel Ogundipe ran the initial check, current sweep, partial matching trials, emitter sweeps and process-corner tests on Windows. He predicted how the gain margin would respond to a current increase, compared failure modes and checked the final 1.1 mA result with ngspice 47. The Windows records preserve the displayed observations. The study used a supplied LNA topology and software framework.

## Code and documentation

The starting material was a supplied Python bias sweep and a copy of IHP transistor models. The two-case starting script is outside the reported protocol. Its current and noise conventions differ from the revised analysis. This repository contains the revised workflow. AI assistance was used to develop and adapt the Python simulation scripts, design follow-up comparisons, perform Linux reference simulations, transcribe the console output and prepare the figures, documentation and tests. The computer-generated operating points are simulations. No custom transistor model, chip fabrication, layout, instrument readings or independent implementation of the published UWB technique is claimed.

The original project scripts were adapted for portable model paths and for exporting the selected deck. The combined runner and checks were added for reproducibility. The Windows runs preceded these packaging changes. Their output and the rerun can differ slightly, especially when the optimiser is near a numerical minimum.

## Data lineage

- Windows console readings from the Ngspice 47 runs were transcribed to CSV after removing local machine paths. The four added 1 mA comparisons were parsed from the saved terminal text. No individual 1.1 mA stress values were inferred from summary statistics.
- Full reference tables were regenerated with ngspice 44.2 on Linux via a local console adapter to the shared library. They reproduce the same model equations and procedure. This cross-platform repeat is not an independent physical validation.
- The check uses a stored set of inductors. The Windows partial run found Lb = 10.00227 nH at 20%, compared with the check value of 10.0054 nH. At the displayed precision S11, S21 and NF agreed. The 1.1 mA final component values in the README come from the reference CSV.
- The supplied protocol does not include the earlier exploratory 0.91 mA nominal point or the 1.125 mA trial that reused a network designed at 1 mA. The final 1.1 mA study computes new interpolation endpoints at that current. These trials answer different questions.
- A separate emitter comparison holds both Lb and Lc fixed. During the 27-case tests, both input inductances can depart from their nominal values and their loss resistances change proportionally. Base bias is regulated in simulation. The study does not assess the accuracy or power cost of a real bias controller.

## Third-party material

The model files in [models](models) retain their IHP PDK Authors notices and [Apache 2.0 licence](models/LICENSE-IHP-Open-PDK.txt). They are the subset bundled in the starting kit. No upstream commit identifier was recorded. The model checksum list records the exact copies used. See [IHP Open PDK](https://github.com/IHP-GmbH/IHP-Open-PDK) and the [source note](models/SOURCE.txt). The repository contains no simulator executables.

Hassani, S., Chen, C.-H. and Nikolova, N. K. (2024). [Design of Impedance Matching Network for Low-Power, Ultra-Wideband Applications](https://www.mdpi.com/2079-9268/14/1/16). The paper motivated the design question. Its broadband results are separate from the 2.4 GHz study.

No additional licence is asserted here for the rest of the project. The IHP licence applies to its covered files.
