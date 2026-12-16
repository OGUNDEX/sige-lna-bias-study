# Bias current and input matching in a 2.4 GHz SiGe LNA

**Israel Ogundipe** · IHP SG13G2 · Python and ngspice · Small-signal circuit simulation

If an amplifier loses gain as its collector current falls, how much of that gain can we recover by matching the input again?

I investigated this question in a common-emitter low-noise amplifier (LNA). At 1 mA, tuning the base inductor alone gave **15.95 dB** of gain. Tuning both input inductors for a near-perfect 50 Ω match brought the gain down to **13.33 dB**. To find out why, I held the base inductance constant and varied the emitter inductance. The input match improved over most of the range, but the gain fell.

The most useful result came from allowing a little more current. At **1.1 mA**, an intermediate network passed **27 of 27** sampled variations at 2.4 GHz. The worst gain margin was only **0.0951 dB**.

[Read the illustrated lab guide](docs/LNA_Lab_Guide.pdf) · [Browse the data](data/README.md) · [Inspect the candidate netlist](circuits/candidate.cir) · [Review contributions](PROVENANCE.md)

![At 1.1 mA the 25% network has positive worst-case matching and gain margins and passes 27 of 27 cases.](docs/figures/corners.png)

## What passed?

The limits below were chosen for this experiment. Each case must meet all three simultaneously. The last column gives the least favourable value of each metric across the 27 cases. Different cases can set those values.

| Metric at 2.4 GHz | Limit | Nominal at 1.1 mA | Worst across 27 |
|---|---:|---:|---:|
| Input reflection, S11 | < −10 dB | −12.58 dB | −10.1708 dB |
| Forward gain, S21 | > 15 dB | 15.79 dB | 15.0951 dB |
| Noise figure | < 2 dB | 1.12 dB | 1.2258 dB |

At a 1.2 V supply, the collector power fell from **6.00 mW at 5 mA to 1.32 mW at 1.1 mA**, a 78% reduction. The 5 mA reference delivered 22.20 dB of gain. The selected design gave up 6.41 dB of that gain while meeting the project's 15 dB floor. This power comparison excludes the base supply and the circuitry needed to generate the bias.

## Circuit

![Circuit with a 50 ohm source, a base inductor, two parallel HBTs sharing one symbol, emitter degeneration, a collector inductor and a 50 ohm load.](docs/figures/circuit.png)

Two parallel `npn13G2` devices, each with `Nx=10`, share one collector, base and emitter. The extra 300 fF capacitor connects base to emitter. The reference model uses series losses corresponding to Q = 15 at 2.4 GHz for Lb, Le and Lc. The bias choke is ideal. The temperature is 27 °C.

| Reference rerun | Lb | Le | Lc | Target total Ic |
|---|---:|---:|---:|---:|
| [Initial check](circuits/check.cir) | 10.0054 nH | 0.3352 nH | 5.2931 nH | 1.0 mA |
| [Selected candidate](circuits/candidate.cir) | 9.8896 nH | 0.3433 nH | 5.2931 nH | 1.1 mA |

For a line-by-line walkthrough, download the project and open [the circuit explorer](docs/circuit_explorer.html) locally in a browser. It explains the **initial check**. The diagram shows both HBTs as one symbol.

## How the comparison works

1. At 5 mA, fit Lb and Le to approach a 50 Ω input and select Lc from a finite gain sweep. Hold Lc fixed for the main study.
2. Sweep ten currents from 8 to 0.5 mA. Compare the unchanged network, retuning Lb only, and retuning both Lb and Le.
3. At each selected current, form intermediate networks. For each inductor, `L = L_base_only + t × (L_both − L_base_only)`. A 25% adjustment means `t = 0.25`. The inductor tolerance used later is ±5%.
4. Hold Lb and Lc fixed for the emitter comparison. At Le = 0.4063 nH, increasing current from 1.0 to 1.1 mA raised gain from 14.800 to 15.254 dB.
5. Lock each chosen nominal network. For each of three HBT corners, apply all nine independent combinations of 0.95, 1.00 and 1.05 to Lb and Le. Keep Lc fixed and readjust Vbb to maintain total collector current.

![The same eleven emitter inductances tested at two bias currents.](docs/figures/emitter.png)

| Adjustment | Passed at 1.0 mA | Passed at 1.1 mA |
|---|---:|---:|
| 10% | 12/27 | 18/27 |
| 15% | 18/27 | 24/27 |
| 20% | 21/27 | 26/27 |
| 25% | 18/27 | **27/27** |
| 30% | 14/27 | 26/27 |

Matching endpoints are recalculated at each bias. For the controlled comparison at identical inductances, use [emitter_comparison.csv](data/windows/emitter_comparison.csv). See [the full 1.1 mA summary](data/windows/summary.csv) for all ten adjustments.

## Check the evidence without ngspice

From the repository root, use Python 3.12 or later. These checks use the standard library.

```powershell
py verify.py
py -m unittest discover -s tests -v
```

On Linux, replace `py` with `python3`. The verifier checks the current tolerance, pass flags, corner combinations, locked component values and summary extrema. It also compares the archived reference runs with the reported Windows values. [Windows data](data/windows) are rounded console records. [Reference data](data/reference) are separate Linux reruns with individual cases.

## Reproduce the simulations

Install the [ngspice console](https://ngspice.sourceforge.io/download.html). The three required HBT model files are included. Run from the repository root. You can use an existing environment containing NumPy, SciPy and Matplotlib.

### Windows PowerShell

```powershell
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
$env:LNA_SPICE = Read-Host "Paste the full path to ngspice_con.exe without quotes"
& $env:LNA_SPICE -v
.\.venv\Scripts\python.exe lab.py check
.\.venv\Scripts\python.exe reproduce.py
```

### Linux

With the ngspice console on PATH and Python venv support installed, run

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python lab.py check
.venv/bin/python reproduce.py
```

The check should give approximately −11.46 dB S11, 15.36 dB S21 and 1.14 dB NF. The full runner includes its own check and creates a fresh `runs/study_*` directory with CSVs, logs, the selected deck, environment information and figures. The separate preliminary check is optional. Run one study at a time in a given checkout. The archived data remain unchanged.

To inspect one circuit without Python, run `ngspice -b circuits/candidate.cir` from the root, or `& $env:LNA_SPICE -b .\circuits\candidate.cir` in PowerShell. The deck prints raw values tagged `RES`. The guide explains how those become dB values.

[Step-by-step commands](docs/REPRODUCE.md) · [Plots from the original readings](docs/figures) · [Model source and terms](models/SOURCE.txt)

## What remains open

The 25% network is the only one of ten tested at 1.1 mA to pass the full grid. This is a finite search. The tests cover one frequency, one temperature and a regulated target current. The 27 combinations have no assigned statistical probabilities. They cannot establish manufacturing yield, a global minimum current, stability, bandwidth, linearity, layout feasibility or measured silicon performance. The first follow-up is to check both ports over frequency with the physical network fixed.

## Background and credit

I ran and interpreted the Windows experiments using a supplied circuit and an AI-assisted simulation framework. [Provenance](PROVENANCE.md) separates my work, the starting material, code assistance and the IHP models. The research question was informed by [Hassani, Chen and Nikolova (2024)](https://www.mdpi.com/2079-9268/14/1/16). This study evaluates a different circuit and process at a single frequency.

Technical references include the [ngspice manual](https://ngspice.sourceforge.io/docs.html), [IHP HBT library documentation](https://ihp-open-pdk-docs.readthedocs.io/en/latest/contents/device_libraries/hbts.html) and [Keysight noise figure definitions](https://helpfiles.keysight.com/csg/pxivna/Applications/Noise_Figure.htm).
