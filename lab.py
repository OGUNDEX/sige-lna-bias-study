"""Run from the extracted folder. Each successful run has its own directory."""
from pathlib import Path
import argparse, csv, datetime, os, platform, shutil, subprocess, sys, json, time
ROOT=Path(__file__).resolve().parent
os.chdir(ROOT)
FRACS="0.05,0.1,0.15,0.2,0.25,0.3,0.35,0.4,0.45,0.5"
JOBS={
 "check":("fixed_tests.py",["--test","check"],1),
 "sweep":("three_way.py",[],30),
 "partial":("three_way.py",["--currents","1","--fractions",FRACS],13),
 "nearby":("three_way.py",["--currents","1.1,1,0.9","--fractions",FRACS],39),
 "emitter":("fixed_tests.py",["--test","emitter"],11),
 "stress":("fixed_tests.py",["--test","stress"],27),
 "capacitor":("three_way.py",["--cp","0","--currents","5,1"],6),
 "highq":("three_way.py",["--q","1000","--currents","5,1"],6),
}
p=argparse.ArgumentParser(description=__doc__)
p.add_argument("step",choices=JOBS)
p.add_argument("--spice",help="Path to ngspice console executable")
p.add_argument("--fraction",type=float,default=0.2,help="stress/emitter selection, from a previous partial run")
args=p.parse_args()
if args.fraction!=0.2 and args.step not in ('emitter','stress'):p.error("Use --fraction only with stress or emitter.")
try:
 import numpy,scipy,matplotlib
except ImportError as e:sys.exit(str(e)+"\nRun python -m pip install -r requirements.txt in the project environment.")
candidates=[args.spice] if args.spice else [os.environ.get("LNA_SPICE"), ROOT/'Spice64/bin/ngspice_con.exe',ROOT/'tools/Spice64/bin/ngspice_con.exe',ROOT/'tools/bin/ngspice_con.exe',ROOT/'bin/ngspice_con.exe',ROOT.parent/'Spice64/bin/ngspice_con.exe',Path('C:/Spice64/bin/ngspice_con.exe'),shutil.which("ngspice_con.exe") if os.name=='nt' else shutil.which('ngspice')]
if not args.spice and (ROOT/'tools').exists():candidates+=list((ROOT/'tools').rglob("ngspice_con.exe"))
spice=next((str(Path(c).resolve()) for c in candidates if c and Path(c).is_file()),None)
if not spice:sys.exit('Cannot find the ngspice console. Extract the Windows archive under tools or use --spice "full path to ngspice_con.exe".')
for f in ('cornerHBT.lib','sg13g2_hbt_mod.lib','sg13g2_hbt_stat.lib'):
 if not (ROOT/'models'/f).is_file():sys.exit("Missing models/"+f+". Extract the complete ZIP.")
script,extra,count=JOBS[args.step]
if args.step in ("stress","emitter"):
 files=sorted((ROOT/"runs").glob("*_partial/results.csv"))
 if not files:sys.exit("Run python lab.py partial first to select the design.")
 extra=extra+["--source",str(files[-1]),"--fraction",str(args.fraction)]
stamp=datetime.datetime.now().strftime("%Y%m%d_%H%M%S_%f")
out=ROOT/'runs'/(stamp+'_'+args.step)
out.mkdir(parents=True)
cmd=[sys.executable,'-u',script,'--models','models','--ngspice',spice,*extra,'--out',str(out/'results.csv')]
if script=='fixed_tests.py':cmd+=['--example',str(out/'example.cir')]
info=dict(time=stamp,step=args.step,command=cmd,platform=platform.platform(),python=platform.python_version(),numpy=numpy.__version__,scipy=scipy.__version__,matplotlib=matplotlib.__version__)
try:
 v=subprocess.run([spice,'-v'],capture_output=True,text=True,errors="replace",timeout=10)
 info["version_text"]=(v.stdout+v.stderr)[:2000]
except Exception as ex:info["version_text"]=str(ex)
(out/'run.json').write_text(json.dumps(info,indent=2),encoding='utf-8')
print("Simulator:",spice,"\nOutput:",out,flush=True)
print("Running",args.step,"... The first tuning step can take a while.",flush=True)
with open(out/'log.txt','w',encoding='utf8') as log:
 job=subprocess.Popen(cmd,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,errors='replace')
 for line in job.stdout:
  print(line,end='',flush=True)
  log.write(line)
 job.wait()
if job.returncode:sys.exit("Run failed. See log.txt in the folder above.")
with open(out/'results.csv',newline='') as fp:rows=list(csv.DictReader(fp))
if len(rows)!=count:sys.exit("Unexpected row count. Inspect results.csv.")
if args.step=='check':
 r=rows[0]
 if not (0.9998<float(r['simulated_dc_mA'])<1.0002 and -13<float(r['s11_dB'])<-10 and 14<float(r['s21_dB'])<17 and 0<float(r['nf_dB'])<3):
  sys.exit("The test ran but the result is outside the expected range. Inspect log.txt and the supplied model files.")
if args.step=='nearby':
 # The follow-up script will select this CSV by default.
 print('Use nearby_stress.py for the 1.1 mA tolerance experiment.')
if args.step!='check':
 from plot_lab import draw
 draw(args.step,rows,out/'plot.png')
print("DONE:",count,"rows in",out)
