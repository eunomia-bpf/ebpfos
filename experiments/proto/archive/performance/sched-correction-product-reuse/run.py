#!/usr/bin/env python3
"""Adjacent-product reuse, ordinary verifier/JIT evidence; no timings."""
from pathlib import Path
import argparse,gzip,json,subprocess,shlex,importlib.util
HERE=Path(__file__).resolve().parent;ROOT=next(p for p in HERE.parents if (p / 'AGENTS.md').is_file());RT=ROOT/'.build/rt-scheduler-frontier-20261015-07'
p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);p.add_argument('--stage',choices=['build','shape','dump','math','switch'],required=True);p.add_argument('--form',default='reuse');a=p.parse_args();out=a.out.resolve();w=out/'work';w.mkdir(parents=True,exist_ok=True)
def command(name,args):
 args=list(map(str,args));r=subprocess.run(args,capture_output=True);(out/(name+'.log.gz')).write_bytes(gzip.compress(json.dumps(dict(argv=args,rc=r.returncode)).encode()+b'\n'+r.stdout+r.stderr));r.check_returncode();return r.stdout
flags=shlex.split(subprocess.check_output(['llvm-config-18','--cxxflags','--ldflags','--libs','core','analysis','asmparser','irreader','bitwriter'],text=True))
if a.stage in ['build','shape']:
 if a.stage=='build':command('baseline-build',['python3',HERE / '../sched-shared-scalar-decisions/run.py','--out',out,'--stage','build'])
 command('reuse-build',['clang++-18','-O2',*flags,'-std=c++17',HERE/'shape.cpp','-o',w/'reuse'])
 command('reuse-controls-build',['clang++-18','-O2',*flags,'-std=c++17',HERE/'controls.cpp','-o',w/'reuse-controls'])
 command('reuse-controls',[w/'reuse-controls'])
 command('undef-control',['python3',HERE/'undef_control.py','--out',out])
 command('reuse-shape',[w/'reuse',w/'shared.bc',w/'reuse.bc']);command('reuse-emit',['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',w/'reuse.bc','-o',w/'reuse.o'])
 command('reuse-math-shape',[w/'reuse',w/'math-shared.bc',w/'math-reuse.bc']);command('reuse-math-emit',['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',w/'math-reuse.bc','-o',w/'math-reuse.o'])
 (out/'reuse-effects.csv.gz').write_bytes(gzip.compress(command('reuse-effects',[w/'ir-counts',w/'shared.bc',w/'reuse.bc'])))
else:
 spec=importlib.util.spec_from_file_location('transport',ROOT/'experiments/rt-live/component_run.py');t=importlib.util.module_from_spec(spec);spec.loader.exec_module(t);image=RT/'coherent-substrate-image/arch/x86/boot/bzImage'
 if a.stage=='dump':
  t.guest(w/('reuse-dump-'+a.form),out/a.form,image,{'control':w/'normal-dump',a.form+'.o':w/(a.form+'.o'),'fields.tsv':RT/'closed-component/fields.tsv'},'/control '+a.form+' > /output/control.log 2>&1\necho $? > /output/control.rc\n','dump');assert gzip.decompress((out/a.form/'dump/control.rc.gz').read_bytes()).strip()==b'0'
 elif a.stage=='math':
  t.guest(w/('reuse-math-'+a.form),out/('reuse-math-'+a.form),image,{'control':w/'normal-arithmetic','math.o':w/('math-shared.o' if a.form in ['base','native'] else 'math-reuse.o')},'/control '+a.form+' > /output/control.log 2>&1\necho $? > /output/control.rc\n','math');assert gzip.decompress((out/('reuse-math-'+a.form)/'math/control.rc.gz').read_bytes()).strip()==b'0'
 else:command('reuse-switch',['python3',HERE / '../sched-wide-digit-division/run.py','--out',out,'--stage','switch','--form',a.form])
print(a.stage,a.form,'complete; no timing')
