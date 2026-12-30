"""Run the published 521-row protocol in a new directory. No previous run is reused."""
from pathlib import Path
import argparse, datetime, json, os, platform, shutil, subprocess, sys
import numpy, scipy, matplotlib

ROOT=Path(__file__).resolve().parent

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--spice',help='Path to the ngspice console')
    args=parser.parse_args()
    exe=args.spice or os.getenv('LNA_SPICE') or shutil.which('ngspice_con.exe') or shutil.which('ngspice')
    if not exe or not Path(exe).is_file():
        parser.error('Set LNA_SPICE or pass --spice with a valid ngspice console path.')
    exe=str(Path(exe).resolve())
    os.environ['LNA_SPICE']=exe
    runs=ROOT/'runs'
    runs.mkdir(exist_ok=True)
    dest=runs/('study_'+datetime.datetime.now().strftime('%Y%m%d_%H%M%S_%f'))
    dest.mkdir()
    print('Study output:',dest,flush=True)
    version=subprocess.run([exe,'-v'],capture_output=True,text=True,errors='replace',timeout=15)
    info=dict(python=platform.python_version(),platform=platform.system(),numpy=numpy.__version__,
              scipy=scipy.__version__,matplotlib=matplotlib.__version__,ngspice=(version.stdout+version.stderr)[:1200])
    (dest/'environment.json').write_text(json.dumps(info,indent=2),encoding='utf8')
    def call(name,script,*args):
        print('Running',name,flush=True)
        with (dest/(name+'.log')).open('w',encoding='utf8') as f:
            job=subprocess.run([sys.executable,'-u',script,*args],cwd=ROOT,stdout=f,stderr=subprocess.STDOUT)
        if job.returncode:sys.exit('Stopped. See '+str(dest/(name+'.log')))
    def lab(step,*args):
        key=step if not args else 'stress_'+str(round(float(args[-1])*100))
        before=set(runs.glob('*_'+step))
        call(key,'lab.py',step,*args)
        new,=set(runs.glob('*_'+step))-before
        shutil.copyfile(new/'results.csv',dest/(key+'.csv'))
        return new
    lab('check')
    lab('sweep')
    lab('partial')
    lab('emitter')
    for v in ['0.20','0.10','0.15','0.25','0.30']:
        lab('stress','--fraction',v)
    nearby=lab('nearby')
    before=set(runs.glob('*_nearby_stress'))
    call('nearby_stress','nearby_stress.py','--source',str(nearby/'results.csv'))
    folder,=set(runs.glob('*_nearby_stress'))-before
    for file in ['emitter_comparison.csv','stress_cases.csv','summary.csv','candidate.cir']:
        shutil.copyfile(folder/file,dest/file)
    for script in ['verify.py','figures.py']:
        subprocess.run([sys.executable,script,str(dest)],check=True,cwd=ROOT)
    print('Full results in',dest)
if __name__=='__main__':main()
