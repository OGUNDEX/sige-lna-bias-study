#!/usr/bin/env python3
"""Fixed-network checks derived from three_way.py. Run through lab.py.
"""
from pathlib import Path
import itertools
import argparse, math, os, re, subprocess, tempfile, csv
import numpy as np
from scipy.optimize import least_squares, minimize_scalar

K_B = 1.380649e-23
T_REF = 290.0             # standard reference noise temperature, kelvin

p = argparse.ArgumentParser()
p.add_argument("--fractions", default="", help="additional fractions between base-only and full tuning, e.g. 0.1,0.2")
p.add_argument("--models", required=True, help="ngspice models folder of the IHP SG13G2 PDK")
p.add_argument("--f0", type=float, default=2.4e9, help="operating frequency, Hz")
p.add_argument("--nx", type=int, default=10, help="HBT emitter multiplier Nx (1-10)")
p.add_argument("--m", type=int, default=2, help="number of HBTs in parallel")
p.add_argument("--cp", type=float, default=300e-15, help="extra base-emitter capacitor Cp, F (0 = none)")
p.add_argument("--vcc", type=float, default=1.2, help="supply, V (keep VCE under 1.6 V)")
p.add_argument("--q", type=float, default=15.0, help="inductor quality factor at f0")
p.add_argument("--inom", type=float, default=5e-3, help="nominal collector current, A")
p.add_argument("--currents", default="8,6,5,4,3,2,1.5,1,0.7,0.5",
               help="collector currents to sweep, mA, comma-separated")
p.add_argument("--corner", default="hbt_typ", help="hbt_typ, hbt_bcs or hbt_wcs")
p.add_argument("--out", default="three_way.csv")
p.add_argument("--ngspice", default="ngspice", help="ngspice program to call (on Windows: full path to ngspice_con.exe)")
p.add_argument("--test",choices=["check","stress","emitter"],required=True)
p.add_argument("--source")
p.add_argument("--fraction",type=float,default=0.2)
p.add_argument("--example",required=True)
a = p.parse_args()

W0 = 2 * math.pi * a.f0
MODELS = os.path.abspath(a.models).replace(os.sep, "/") if os.name == "nt" else a.models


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

# Store a representative SPICE deck for inspection. The model path is absolute.
ic=1e-3
if a.test=='check':
    design=(10.00540537184068,0.3351556552420234,5.293108136301389)
    cases=[('hbt_typ',1,1,1)]
else:
    with open(a.source,newline='') as fp: allrows=list(csv.DictReader(fp))
    def row(name):
        for r in allrows:
            if r['case']==name and float(r['target_mA'])==1.0:return r
        raise ValueError('No '+name+' in the selected results file. Choose a sampled fraction.')
    chosen=row(f'partial_{a.fraction:g}')
    design=tuple(float(chosen[k]) for k in ['lb_nH','le_nH','lc_nH'])
    print('Selected design from',a.source,chosen['case'],design)
    if a.test=='stress':
        cases=list(itertools.product(['hbt_typ','hbt_bcs','hbt_wcs'],[1,0.95,1.05],[1,0.95,1.05],[1]))
    else:
        low=float(row('base_only')['le_nH'])
        high=float(row('both')['le_nH'])
        cases=[('hbt_typ',1,float(x)/design[1],1) for x in np.linspace(low,high,11)]
last=None
rows=[]
for corner,mb,me,mc in cases:
    a.corner=corner
    if last!=corner:
        vbes=vbe_for_currents([ic])
        last=corner
    b,e,c=(n*k*1e-9 for n,k in zip(design,[mb,me,mc]))
    r=at_current(ic,b,e,c)
    if not (0.4<=r['vce']<=1.6 and 0.65<=r['vbe']<=0.96 and r['ic']/a.m<0.003*a.nx):
        raise RuntimeError("Outside model range.")
    if not rows:Path(a.example).write_text(r['circuit'],encoding='utf8')
    bad=[n for n,fail in [('S11',r['s11_db']>=-10),('S21',r['s21_db']<=15),('NF',r['nf_db']>=2)] if fail]
    rows.append(dict(corner=corner,lb_scale=mb,le_scale=me,lb_nH=b*1e9,le_nH=e*1e9,lc_nH=c*1e9,
        simulated_dc_mA=1000*r['ic'],s11_dB=r['s11_db'],s21_dB=r['s21_db'],nf_dB=r['nf_db'],
        example_limits_missed=' '.join(bad) or 'none',vbe_V=r['vbe'],vce_V=r['vce'],zin_real_ohm=r['zin'].real,zin_imag_ohm=r['zin'].imag))
    print(f"{corner} Lb={b*1e9:.4f} Le={e*1e9:.4f} nH | S11={r['s11_db']:.2f} S21={r['s21_db']:.2f} NF={r['nf_db']:.2f} dB | missed: {rows[-1]['example_limits_missed']}")
with open(a.out,'w',newline='') as f:
    w=csv.DictWriter(f,fieldnames=list(rows[0]))
    w.writeheader()
    w.writerows(rows)
print(sum(r['example_limits_missed']=='none' for r in rows),'of',len(rows),'sampled cases met all three example limits.')
