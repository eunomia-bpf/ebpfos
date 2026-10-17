#!/usr/bin/env python3
"""Share scalar selection decisions; ordinary KVM checks, no timing study."""
from pathlib import Path
import argparse,gzip,json,subprocess,shlex,importlib.util
HERE=Path(__file__).resolve().parent;ROOT=next(p for p in HERE.parents if (p / 'AGENTS.md').is_file());RT=ROOT/'.build/rt-scheduler-frontier-20261015-07';PRIOR=HERE / '../sched-division-normalization'
p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);p.add_argument('--stage',choices=['build','dump','math','switch'],required=True);p.add_argument('--form',default='shared');a=p.parse_args();out=a.out.resolve();w=out/'work';w.mkdir(parents=True,exist_ok=True)
def command(name,args):
 args=list(map(str,args));r=subprocess.run(args,capture_output=True);(out/(name+'.log.gz')).write_bytes(gzip.compress(json.dumps(dict(argv=args,rc=r.returncode)).encode()+b'\n'+r.stdout+r.stderr));r.check_returncode();return r.stdout
flags=shlex.split(subprocess.check_output(['llvm-config-18','--cxxflags','--ldflags','--libs','core','analysis','asmparser','irreader','bitwriter'],text=True));inc=['-I'+str(RT/'libbpf-include'),'-I'+str(ROOT/'kernel/tools/include/uapi'),'-I'+str(ROOT/'kernel/tools/lib'),'-I'+str(ROOT/'kernel/tools/include'),'-I'+str(ROOT)]
if a.stage=='build':
 command('normalization-build',['python3',PRIOR/'run.py','--out',out,'--stage','build'])
 for name in ['shape','controls']:command('decision-'+name+'-build',['clang++-18','-O2',*flags,'-std=c++17',HERE/(name+'.cpp'),'-o',w/('decision-'+name)])
 command('decision-controls',[w/'decision-controls'])
 command('helper-decisions',[w/'decision-shape',w/'normal-helper.bc',w/'shared-helper.bc'])
 command('shared-shape',[w/'shape',w/'baseline.bc',w/'shared-helper.bc',w/'shared-unprepared.bc','inline']);command('shared-prepare',['opt-18','-load-pass-plugin='+str(w/'prepare.so'),'-passes=ebpfos-component-elf,verify',w/'shared-unprepared.bc','-o',w/'shared-preproduct.bc']);command('shared-product',[w/'product-shape',w/'shared-preproduct.bc',w/'shared.bc']);command('shared-emit',['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',w/'shared.bc','-o',w/'shared.o'])
 command('math-base-compile',['clang++-18','-target','bpf','-mcpu=v3','-O2','-g','-fno-exceptions','-fno-rtti','-std=c++17',*inc,'-emit-llvm','-c',PRIOR/'math.bpf.cpp','-o',w/'math-base.bc']);command('math-decisions',[w/'decision-shape',w/'math-base.bc',w/'math-shared.bc'])
 for form in ['base','shared']:command('math-'+form+'-emit',['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',w/('math-'+form+'.bc'),'-o',w/('math-'+form+'.o')])
 (out/'decision-effects.csv.gz').write_bytes(gzip.compress(command('decision-effects',[w/'ir-counts',w/'narrowed.bc',w/'shared.bc'])))
else:
 spec=importlib.util.spec_from_file_location('transport',ROOT/'experiments/rt-live/component_run.py');t=importlib.util.module_from_spec(spec);spec.loader.exec_module(t);image=RT/'coherent-substrate-image/arch/x86/boot/bzImage'
 if a.stage=='dump':
  t.guest(w/('decision-dump-'+a.form),out/a.form,image,{'control':w/'normal-dump',a.form+'.o':w/(a.form+'.o'),'fields.tsv':RT/'closed-component/fields.tsv'},'/control '+a.form+' > /output/control.log 2>&1\necho $? > /output/control.rc\n','dump');assert gzip.decompress((out/a.form/'dump/control.rc.gz').read_bytes()).strip()==b'0'
 elif a.stage=='math':
  t.guest(w/('decision-math-'+a.form),out/('decision-math-'+a.form),image,{'control':w/'normal-arithmetic','math.o':w/('math-base.o' if a.form=='base' else 'math-shared.o')},'/control '+a.form+' > /output/control.log 2>&1\necho $? > /output/control.rc\n','math');assert gzip.decompress((out/('decision-math-'+a.form)/'math/control.rc.gz').read_bytes()).strip()==b'0'
 else:command('decision-switch',['python3',HERE / '../sched-wide-digit-division/run.py','--out',out,'--stage','switch','--form',a.form])
print(a.stage,a.form,'complete; no timing')
