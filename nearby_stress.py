"""Compare 1.0 and 1.1 mA on the same emitter grid, then stress the 1.1 mA designs.
Run from the Windows lna_kit folder after lab.py nearby. The circuit and bias functions
are adapted from fixed_tests.py. The original lab files are never edited.
"""
from pathlib import Path
import itertools, datetime, shutil, json, platform
import argparse, math, os, re, subprocess, tempfile, csv
import numpy as np

K_B=1.380649e-23
T_REF=290.0
p=argparse.ArgumentParser(description=__doc__)
p.add_argument('--source', type=Path, help='Path to the nearby results.csv, defaults to the latest run')
p.add_argument('--ngspice',default=os.environ.get('LNA_SPICE') or shutil.which('ngspice_con.exe') or shutil.which('ngspice'))
p.add_argument('--models',default='models')
a=p.parse_args()
a.f0,a.nx,a.m,a.cp,a.vcc,a.q,a.corner=2.4e9,10,2,300e-15,1.2,15.,'hbt_typ'
if not a.ngspice or not Path(a.ngspice).is_file():p.error('Set LNA_SPICE to the full path of ngspice_con.exe.')
if not (Path(a.models)/'cornerHBT.lib').is_file():p.error('Run this script from your lna_kit folder.')
if not a.source:
    files=sorted(Path('runs').glob('*_nearby/results.csv'))
    if not files:p.error('Run lab.py nearby first.')
    a.source=files[-1]
with a.source.open(newline='',encoding='utf-8-sig') as f:
    source=list(csv.DictReader(f))
def get(m,name):
    matches=[r for r in source if float(r['target_mA'])==m and r['case']==name]
    if len(matches)!=1:raise ValueError('Use the results.csv from lab.py nearby.')
    r=matches[0]
    if (float(r['frequency_Hz']),float(r['Q']),round(float(r['Cp_fF'])),r['corner'])!=(a.f0,a.q,300,'hbt_typ'):
        raise ValueError('Source settings do not match the standard 2.4 GHz experiment.')
    return tuple(float(r[k]) for k in ('lb_nH','le_nH','lc_nH'))
designs={i:get(1.1,f'partial_{i/100:g}') for i in range(5,51,5)}
out=Path('runs')/(datetime.datetime.now().strftime('%Y%m%d_%H%M%S_%f')+'_nearby_stress')
out.mkdir(parents=True)
print('Source:',a.source,'\nOutput:',out,flush=True)
shutil.copyfile(a.source,out/'input_nearby.csv')
v=subprocess.run([a.ngspice,'-v'],capture_output=True,text=True,errors='replace',timeout=15)
(out/'settings.json').write_text(json.dumps(dict(source=str(a.source),python=platform.python_version(),ngspice=(v.stdout+v.stderr)[:1500],models=str(a.models),Q=a.q,Vcc=a.vcc,f0=a.f0,Cp=a.cp,Nx=a.nx,m=a.m),indent=2))
W0 = 2 * math.pi * a.f0
MODELS = Path(a.models).resolve().as_posix() if os.name == "nt" else Path(a.models).as_posix()


def netlist(vbe, lb, le, lc, control):
    rlb, rle, rlc = W0 * lb / a.q, W0 * le / a.q, W0 * lc / a.q
    hbts = "\n".join(f"XQ{i} c b e 0 npn13G2 Nx={a.nx}" for i in range(a.m))
    return f"""* SG13G2 2.4 GHz CE LNA
.lib '{MODELS}/cornerHBT.lib' {a.corner}
Vs   src 0 dc 0 ac 1
Rs   src in 50 noisy=0
Cblk in g 100p
Lb   g gb {lb:.11e}
Rlb  gb b {max(rlb,1e-6):.11e}
Vbb  vb 0 {vbe:.10f}
Lchb vb b 1u
{hbts}
Cp   b e {max(a.cp,1e-18):.11e}
Le   e e1 {max(le,1e-15):.11e}
Rle  e1 0 {max(rle,1e-6):.11e}
Vcc  vcc 0 {a.vcc}
Lc   vcc cl {lc:.11e}
Rlc  cl c {max(rlc,1e-6):.11e}
Cout c out 10p
Rl   out 0 50 noisy=0
.temp 27
.control
set noaskquit
set numdgt=12
{control}
quit
.endc
.end
"""


def run(text):
    with tempfile.NamedTemporaryFile("w", suffix=".cir", delete=False) as f:
        f.write(text)
        path = f.name
    try:
        r = subprocess.run([a.ngspice, "-b", path], capture_output=True, text=True, timeout=120)
    finally:
        os.unlink(path)
    vals = dict(re.findall(r"^RES (\w+) = ?([-+0-9.eE]+)", r.stdout, re.M))
    if r.returncode or not vals or "error:" in r.stderr.lower():
        raise RuntimeError("ngspice produced no results:\n" + r.stdout[-2000:] + r.stderr[-2000:])
    return {k: float(v) for k, v in vals.items()}


def vbe_for_currents(currents):
    """DC sweep of the base bias; interpolate the VBE that gives each target Ic."""
    ctl = """op
dc Vbb 0.70 1.00 0.0005
let ic = -i(Vcc)
let vv = v(vb)
let n = length(ic)
let k = 0
while k < n
  let vk = vv[k]
  let ik = ic[k]
  echo "RES v$&k = $&vk"
  echo "RES i$&k = $&ik"
  let k = k + 1
end"""
    res = run(netlist(0.85, 1e-9, 0.3e-9, 3e-9, ctl))
    n = len([k for k in res if k.startswith("v")])
    vs = np.array([res[f"v{k}"] for k in range(n)])
    ics = np.array([res[f"i{k}"] for k in range(n)])
    return {ic: float(np.interp(math.log(ic), np.log(np.maximum(ics, 1e-12)), vs)) for ic in currents}


def ac_point(vbe, lb, le, lc):
    ctl = f"""op
let icq = @vcc[i]
let vcq = v(c) - v(e)
let vbq = v(b) - v(e)
echo "RES vce = $&vcq"
echo "RES vbe = $&vbq"
echo "RES ic = $&icq"
ac lin 1 {a.f0} {a.f0}
let iin = (v(src) - v(in)) / 50
let zin = v(in) / iin
let s21 = 2 * v(out)
let zr = real(zin)
let zi = imag(zin)
let s2r = real(s21)
let s2i = imag(s21)
echo "RES zr = $&zr"
echo "RES zi = $&zi"
echo "RES s21r = $&s2r"
echo "RES s21i = $&s2i"
noise v(out) Vs lin 1 {a.f0} {a.f0}
setplot noise1
let vn = inoise_spectrum
echo "RES vn = $&vn"
"""
    circuit=netlist(vbe, lb, le, lc, ctl)
    r = run(circuit)
    zin = complex(r["zr"], r["zi"])
    s11 = (zin - 50) / (zin + 50)
    # Record residual reflection directly, without the original -60 dB display limit.
    s21 = complex(r["s21r"], r["s21i"])
    # Both external resistors are noiseless. Add the source term analytically.
    nf = 10 * math.log10(1 + r["vn"] ** 2 / (4 * K_B * T_REF * 50))
    return dict(circuit=circuit, ic=-r["ic"], vce=r["vce"], vbe=r["vbe"], zin=zin, s11_db=20 * math.log10(max(1e-16, abs(s11))),
                s21_db=20 * math.log10(abs(s21)), nf_db=nf)


def at_current(ic, lb, le, lc):
    """Readjust base voltage when any series resistance changes with L."""
    vb = vbes[ic]
    for _ in range(12):
        r = ac_point(vb, lb, le, lc)
        if r["ic"] <= 0:
            raise RuntimeError("No forward collector current")
        if abs(r["ic"]/ic - 1) < 0.0001:
            return r
        # Near exponential operation, one thermal voltage per e-fold.
        vb += 0.02586 * math.log(ic / r["ic"])
    raise RuntimeError(f"Unable to set Ic = {ic} A. Check the requested operating point.")

def evaluate(m,design,x=1,y=1):
    b,e,c=design[0]*x,design[1]*y,design[2]
    r=at_current(m*1e-3,b*1e-9,e*1e-9,c*1e-9)
    if not (0.4<=r['vce']<=1.6 and 0.65<=r['vbe']<=0.96 and r['ic']/a.m<0.003*a.nx):
        raise RuntimeError('Outside model range.')
    s,g,n=r['s11_db'],r['s21_db'],r['nf_db']
    if not all(math.isfinite(v) for v in [s,g,n]):raise ValueError('Non-finite RF metric')
    bad=' '.join(k for k,fail in [('S11',s>=-10),('S21',g<=15),('NF',n>=2)] if fail) or 'none'
    if m == 1.1 and a.corner == 'hbt_typ' and design == designs[25] and x == y == 1:
        (out/'candidate.cir').write_text(r['circuit'].replace(MODELS+'/cornerHBT.lib','models/cornerHBT.lib'),encoding='utf-8')
    return dict(target_mA=m,simulated_dc_mA=r['ic']*1000,corner=a.corner,lb_scale=x,le_scale=y,
                lb_nH=b,le_nH=e,lc_nH=c,s11_dB=s,s21_dB=g,nf_dB=n,example_limits_missed=bad)
def save(name,rows):
    with (out/name).open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
def passes(r):return r['example_limits_missed']=='none'

# Reuse the same 11 emitter inductances and same Lb and Lc for both currents.
b,_,c=get(1.0,'partial_0.2')
grid=np.linspace(get(1.0,'base_only')[1],get(1.0,'both')[1],11)
vbes=vbe_for_currents([m*1e-3 for m in [1.0,1.1]])
control=[]
print('Same inductors at both currents. Lb = %.5f nH, Lc = %.5f nH'%(b,c),flush=True)
for e in grid:
    pair=[evaluate(m,(b,e,c)) for m in [1.0,1.1]]
    control.extend(pair)
    print(f"Le {e:.4f} nH | "+' | '.join(f"{r['target_mA']:.1f} mA: S11 {r['s11_dB']:.3f} S21 {r['s21_dB']:.3f} NF {r['nf_dB']:.3f} missed {r['example_limits_missed']}" for r in pair),flush=True)
save('emitter_comparison.csv',control)

# Lock each partial network designed at 1.1 mA. Regulate current by readjusting Vbb only.
stress=[]
for corner in ['hbt_typ','hbt_bcs','hbt_wcs']:
    a.corner=corner
    vbes=vbe_for_currents([1.1*1e-3])
    print('Testing',corner,flush=True)
    for pct,d in designs.items():
        for x,y in itertools.product((1.,.95,1.05),repeat=2):
            stress.append(dict(adjustment_pct=pct,**evaluate(1.1,d,x,y)))
save('stress_cases.csv',stress)
summary=[]
print('Adjustment | Passed | Worst S11 | Min S21 | Max NF  (dB)')
for pct in designs:
    q=[r for r in stress if r['adjustment_pct']==pct]
    assert len(q)==27
    row=dict(adjustment_pct=pct,passed=sum(map(passes,q)),worst_s11_dB=max(r['s11_dB'] for r in q),min_s21_dB=min(r['s21_dB'] for r in q),max_nf_dB=max(r['nf_dB'] for r in q))
    summary.append(row)
    print(f"{pct:3d}%         {row['passed']:2d}/27   {row['worst_s11_dB']:9.4f}   {row['min_s21_dB']:8.4f}   {row['max_nf_dB']:.4f}")
save('summary.csv',summary)
print('DONE: 22 emitter cases and 270 stress cases in',out.resolve())
