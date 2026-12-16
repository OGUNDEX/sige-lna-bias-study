# Run the steps individually

Set up the environment from the [README](../README.md) and run from the repository root in the same PowerShell session. After each command, wait for DONE. The new directory is printed on the console. For an automatic replay use `reproduce.py` instead.

```powershell
$py = ".\.venv\Scripts\python.exe"
& $py lab.py check
& $py lab.py sweep
& $py lab.py partial
& $py lab.py emitter
& $py lab.py stress
& $py lab.py stress --fraction 0.10
& $py lab.py stress --fraction 0.15
& $py lab.py stress --fraction 0.25
& $py lab.py stress --fraction 0.30
& $py lab.py nearby
& $py nearby_stress.py
```

The default stress fraction is 0.20. The emitter and stress jobs read the latest partial CSV and test 1 mA. The nearby stress program reads the latest nearby CSV and tests 1.1 mA. To specify a file explicitly, supply `--source` followed by the path to the generated nearby results.csv. Archived Windows transcripts do not contain all required columns. Use the output of a fresh nearby job or data/reference/nearby.csv.

## Read a full run

```powershell
$study = Get-ChildItem .\runs -Directory -Filter "study_*" |
    Sort-Object Name -Descending | Select-Object -First 1
& $py verify.py $study.FullName
Import-Csv (Join-Path $study.FullName "summary.csv") | Format-Table
```

For an automatic replay, all summary and individual data are copied into the study folder. Each individual lab step also retains its own files. Running `figures.py` with no argument redraws the published Windows plots. With a study folder argument it produces new plots there from the rerun.

## Other experiments

`lab.py capacitor` takes Cp close to zero and `lab.py highq` uses Q = 1000. Both recompute the nominal network. These optional comparisons are outside the 521 cases. Their output is unsuitable for an isolated comparison with a locked-inductor network. The original two-case script was superseded in this workflow.

## Recover from common problems

- **Console missing.** Run `Test-Path $env:LNA_SPICE` and `& $env:LNA_SPICE -v`. A new PowerShell session needs the variable set again. Keep the extracted distribution together.
- **Python alias or dependency error.** Use `py --version` and the virtual environment executable. Install requirements through that same executable.
- **Model file missing.** Run from the project root and keep the complete models folder. On Linux, try a path without spaces if your SPICE installation cannot parse an absolute path.
- **Unexpected pass count.** Check the model hashes, version, current target and matching endpoints. Compare the individual unrounded rows before interpreting the difference.
- **Incomplete run.** Check the step log. Start a fresh run after correcting the problem. Keep runs/ local, since its JSON and netlists can contain absolute paths.
