#!/usr/bin/env python3
"""Three-way comparison adapted from the supplied lna_sweep.py. See README.md.
Single-frequency three-way comparison using the same common-emitter circuit.
"""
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
    r = run(netlist(vbe, lb, le, lc, ctl))
    zin = complex(r["zr"], r["zi"])
    s11 = (zin - 50) / (zin + 50)
    # Record residual reflection directly, without the original -60 dB display limit.
    s21 = complex(r["s21r"], r["s21i"])
    # Both external resistors are noiseless. Add the source term analytically.
    nf = 10 * math.log10(1 + r["vn"] ** 2 / (4 * K_B * T_REF * 50))
    return dict(ic=-r["ic"], vce=r["vce"], vbe=r["vbe"], zin=zin, s11_db=20 * math.log10(max(1e-16, abs(s11))),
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

def match(ic, lc, start):
    def err(logL):
        z = at_current(ic, *np.exp(logL), lc)["zin"]
        return [(z.real - 50)/50, z.imag/50]
    result = least_squares(err, np.log(start), diff_step=1e-4, max_nfev=60,
                           bounds=(np.log([1e-11,1e-12]), np.log([60e-9,5e-9])))
    if not result.success or np.linalg.norm(result.fun) > 0.002:
        raise RuntimeError(f"Could not obtain a close two-inductor match at {ic*1000:g} mA")
    return tuple(np.exp(result.x))

currents = [float(v)*1e-3 for v in a.currents.split(",")]
if min(currents+[a.inom,a.q,a.f0,a.vcc,a.m])<=0 or not 1<=a.nx<=10 or a.cp<0:
    p.error("Check current, frequency, Q, supply, transistor and capacitor settings.")
vbes = vbe_for_currents(sorted(set(currents+[a.inom])))
lb, le = match(a.inom, 3e-9, (3e-9,0.3e-9))
lc = max(np.geomspace(0.5e-9,40e-9,40), key=lambda l: at_current(a.inom,lb,le,l)["s21_db"])
lb, le = match(a.inom, lc, (lb,le))
print(f"Nominal Lb, Le, Lc (nH): {lb*1e9:.4f}, {le*1e9:.4f}, {lc*1e9:.4f}")
rows = []
for ic in currents:
    # One free inductor: minimise reflected power at f0 with Le held fixed.
    def reflected(lb_nH):
        z = at_current(ic, lb_nH*1e-9, le, lc)["zin"]
        return abs((z-50)/(z+50))**2
    opt = minimize_scalar(reflected,bounds=(0.01,60),method="bounded")
    if not opt.success:
        raise RuntimeError("Base-only optimisation failed")
    both = match(ic,lc,(lb,le))
    base = (opt.x*1e-9, le)
    cases = [("fixed",(lb,le)), ("base_only",base), ("both",both)]
    for v in filter(None,a.fractions.split(",")):
        t = float(v)
        if not 0<t<1:
            p.error("Fractions must be strictly between zero and one")
        pair = tuple(x + t*(y-x) for x,y in zip(base,both))
        cases.append((f"partial_{t:g}",pair))
    for name,(b,e) in cases:
        r = at_current(ic,b,e,lc)
        if not (0.4 <= r["vce"] <= 1.6 and 0.65 <= r["vbe"] <= 0.96 and r["ic"]/a.m < 0.003*a.nx):
            raise RuntimeError("Bias outside the HBT model range. Inspect VCE, VBE and current per HBT.")
        failed = [k for k,v in [("S11",r["s11_db"]>=-10),("S21",r["s21_db"]<=15),("NF",r["nf_db"]>=2)] if v]
        rows.append(dict(target_mA=ic*1e3, case=name, simulated_dc_mA=r["ic"]*1e3,
            s11_dB=r["s11_db"], s21_dB=r["s21_db"], nf_dB=r["nf_db"],
            example_limits_missed=" ".join(failed) or "none",lb_nH=b*1e9,le_nH=e*1e9,lc_nH=lc*1e9,
            zin_real_ohm=r["zin"].real,zin_imag_ohm=r["zin"].imag,
            vce_V=r["vce"],vbe_V=r["vbe"],collector_supply_mW=r["ic"]*a.vcc*1e3,
            frequency_Hz=a.f0,corner=a.corner,Q=a.q,Cp_fF=a.cp*1e15))
        print(f"{ic*1000:5.2f} mA  {name:10s} S11 {r['s11_db']:8.2f}  S21 {r['s21_db']:6.2f}  NF {r['nf_db']:5.2f} dB",flush=True)
with open(a.out, "w", newline="") as stream:
    w = csv.DictWriter(stream,fieldnames=list(rows[0]))
    w.writeheader()
    w.writerows(rows)
print("Saved",a.out)
