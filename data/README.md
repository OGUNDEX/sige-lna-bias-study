# Data dictionary

Use [windows](windows) for the reported observations and [reference](reference) for the full numeric rerun. Do not add the two sets together. Windows used Python 3.14.5, NumPy 2.5.5, SciPy 1.18.1, Matplotlib 3.11.2 and ngspice 47. The Linux rerun used Python 3.12.16, NumPy 2.3.5, SciPy 1.17.0, Matplotlib 3.10.8 and ngspice 44.2.

| Step | Cases | Windows table | Linux table |
|---|---:|---|---|
| Initial point | 1 | [check](windows/check.csv) | [check](reference/check.csv) |
| Ten currents, three choices | 30 | [sweep](windows/sweep.csv) | [sweep](reference/sweep.csv) |
| Partial matching at 1 mA | 13 | [partial](windows/partial.csv) | [partial](reference/partial.csv) |
| Emitter sweep | 11 | [emitter](windows/emitter.csv) | [emitter](reference/emitter.csv) |
| Five 1 mA stress grids | 135 | [combined](windows/stress_1mA.csv) | [10](reference/stress_10.csv), [15](reference/stress_15.csv), [20](reference/stress_20.csv), [25](reference/stress_25.csv), [30](reference/stress_30.csv) |
| Three nearby currents | 39 | [nearby](windows/nearby.csv) | [nearby](reference/nearby.csv) |
| Paired emitter sweep | 22 | [pairs](windows/emitter_comparison.csv) | [pairs](reference/emitter_comparison.csv) |
| Ten 1.1 mA stress grids | 270 | [ten summaries](windows/summary.csv) | [270 rows](reference/stress_cases.csv), [ten summaries](reference/summary.csv) |

The 521 cases include deliberately repeated settings. The Windows folder contains 251 individual observations plus ten summaries of 270 more. The 10 summary rows are excluded from the count. The matching search and DC tuning use additional internal simulator calls.

## Columns

- `target_mA` means total target collector current for the parallel pair. `simulated_dc_mA` is the positive current delivered by Vcc. Where target is absent, check, emitter and stress_10 through stress_30 use 1.0 mA. Both summary tables use 1.1 mA.
- `case` identifies the matching strategy. The numeric suffix of `partial_0.25` is a fraction. The same fraction appears as 25 in `adjustment_pct`. `lb_scale` and `le_scale` in stress tests multiply the nominal inductances. In the single emitter sweep, le_scale is relative to the chosen emitter inductance.
- `lb_nH`, `le_nH`, `lc_nH` are the base, emitter and collector inductances in nanohenries. `Cp_fF` is the external base-emitter capacitor in femtofarads. `Q` is dimensionless. `frequency_Hz` is the single test frequency.
- `vbe_V`, `vce_V` are DC terminal voltage differences. `collector_supply_mW` equals the simulated current in mA times 1.2 V. Impedance columns give the real and imaginary input impedance in ohms at the node named in.
- `s11_dB` and `s21_dB` are 20 log10 of wave magnitudes. `nf_dB` is 10 log10 of the noise factor. An extremely small S11 magnitude can produce readings below −100 dB. Report such residuals as below −60 dB rather than a prediction of physical precision.
- `missed` or `example_limits_missed` lists every failed metric. Use unrounded numbers when available. `none` means all strict inequalities passed. `passed` counts joint passes. The summary takes maximum S11, minimum S21 and maximum NF by adjustment.
- `hbt_typ`, `hbt_bcs` and `hbt_wcs` are model sections. They have no associated probabilities here. The Windows console does not print all the fields available in the reference CSVs.

Run `python verify.py` from the project root to recompute the archived results. A tolerance of 0.02 dB for displayed gain and NF and 0.21 dB for displayed S11 covers rounding and the small change in the optimised Lb. The comparison groups pairs of S11 values below −60 dB. These cross-platform checks do not relax the circuit pass limits.

## Separate explorations

[High Q](controls/highq.csv) and [Cp near zero](controls/capacitor.csv) each have six Linux reference cases. They are outside the 521-row core experiment. Recreate them with the optional commands in [the run notes](../docs/REPRODUCE.md). Neither trial holds the original network fixed.
