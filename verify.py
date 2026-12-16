"""Audit a full run without SPICE or third-party Python packages."""
import csv, itertools, math, sys
from pathlib import Path
ROOT=Path(__file__).resolve().parent
W=ROOT/'data/windows'
REF=ROOT/'data/reference'
COUNT=dict(check=1,sweep=30,partial=13,emitter=11,nearby=39,emitter_comparison=22,stress_cases=270)
COUNT.update({f'stress_{i}':27 for i in range(10,31,5)})
METRICS=['s11_dB','s21_dB','nf_dB']
def read(root,key):
    with (root/(key+'.csv')).open(newline='',encoding='utf-8-sig') as f:
        return list(csv.DictReader(f))
def require(truth,where):
    if not truth:raise ValueError(str(where))
def failures(s,g,n):
    require(all(math.isfinite(x) for x in [s,g,n]),'Non-finite result')
    return ' '.join(k for k,miss in [('S11',s>=-10),('S21',g<=15),('NF',n>=2)] if miss) or 'none'
def missed(r):return failures(*(float(r[k]) for k in METRICS))
def key(r):return r['corner'],float(r['lb_scale']),float(r['le_scale'])
def check_grid(group):
    expect=set(itertools.product(['hbt_typ','hbt_bcs','hbt_wcs'],[.95,1,1.05],[.95,1,1.05]))
    require(len(group)==27 and {key(r) for r in group}==expect,'Incomplete or duplicated corner grid')
    return sum(missed(r)=='none' for r in group)
def verify(d=REF):
    data={k:read(d,k) for k in COUNT}
    for k,rows in data.items():
        require(len(rows)==COUNT[k],k)
        for r in rows:
            require(missed(r)==r['example_limits_missed'],(k,r))
            ma=float(r.get('target_mA',1))
            require(abs(float(r['simulated_dc_mA'])/ma-1)<.000101,('bias',k,r))
            if 'zin_real_ohm' in r:
                z=complex(float(r['zin_real_ohm']),float(r['zin_imag_ohm']))
                s=20*math.log10(max(1e-16,abs((z-50)/(z+50))))
                require(abs(s-float(r['s11_dB']))<1e-5,('S11',k,r))
    first=[check_grid(data[f'stress_{p}']) for p in range(10,31,5)]
    summary=read(d,'summary')
    require(len(summary)==10 and {int(r['adjustment_pct']) for r in summary}==set(range(5,51,5)),'Summary grid')
    for r in summary:
        pct=int(r['adjustment_pct'])
        rows=[v for v in data['stress_cases'] if int(v['adjustment_pct'])==pct]
        require(all(float(v['target_mA'])==1.1 for v in rows),'Wrong target current')
        require(check_grid(rows)==int(r['passed']),('pass count',pct))
        nominal=next(v for v in data['nearby'] if float(v['target_mA'])==1.1 and v['case']==f'partial_{pct/100:g}')
        for v in rows:
            for field,scale in [('lb_nH',float(v['lb_scale'])),('le_nH',float(v['le_scale'])),('lc_nH',1)]:
                require(math.isclose(float(v[field]),float(nominal[field])*scale,rel_tol=1e-8),('locked design',pct))
        for k,m,fn in zip(['worst_s11_dB','min_s21_dB','max_nf_dB'],METRICS,[max,min,max]):
            require(abs(float(r[k])-fn(float(v[m]) for v in rows))<1e-7,(k,pct))
    print('Verified',sum(COUNT.values()),'simulation rows. Pass counts in increasing adjustment order:')
    print('1.0 mA, 10 to 30%',first)
    print('1.1 mA,  5 to 50%',[int(r['passed']) for r in summary])
    if d.resolve()==REF.resolve():
        w=read(W,'stress_1mA')
        require(len(w)==135 and [sum(missed(r)=='none' for r in w if int(r['adjustment_pct'])==p) for p in range(10,31,5)]==first,'Windows 1 mA')
        for k in ['check','sweep','partial','emitter','nearby','emitter_comparison']:
            win=read(W,k)
            require(len(win)==COUNT[k],('Windows',k))
            for a,b in zip(win,data[k]):
                if 'case' in a: require(a['case']==b['case'],(k,a))
                if 'target_mA' in a:require(math.isclose(float(a['target_mA']),float(b['target_mA'])),(k,a))
                for f in METRICS:
                    x,y=float(a[f]),float(b[f])
                    if f=='s11_dB' and max(x,y)<-60:continue
                    require(abs(x-y)<(.21 if f=='s11_dB' else .02),('Windows numeric agreement',k,a,b))
        win=read(W,'summary')
        require(len(win)==len(summary),'Summary length')
        for a,b in zip(win,summary):
            require(all(abs(float(a[k])-float(b[k]))<=.000051 for k in a),('Windows summary',a,b))
        print('Windows pass counts and all ten 1.1 mA summary rows agree at reported precision.')
if __name__=='__main__':verify(Path(sys.argv[1]) if len(sys.argv)>1 else REF)
