#!/usr/bin/env python3
"""Read-only borrowed inputs, focused code generation and KVM; no timings."""
from pathlib import Path
import argparse,gzip,importlib.util,json,shlex,subprocess
HERE=Path(__file__).resolve().parent;ROOT=next(p for p in HERE.parents if (p / 'AGENTS.md').is_file());RT=ROOT/'.build/rt-scheduler-frontier-20261015-07'
p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);p.add_argument('--stage',choices=['build','dump','math'],required=True);p.add_argument('--form',default='carry');a=p.parse_args();out=a.out.resolve();w=out/'work';w.mkdir(parents=True,exist_ok=True)
def command(name,args):
 args=list(map(str,args));r=subprocess.run(args,capture_output=True);(out/(name+'.log.gz')).write_bytes(gzip.compress(json.dumps(dict(argv=args,rc=r.returncode)).encode()+b'\n'+r.stdout+r.stderr));r.check_returncode();return r.stdout
flags=shlex.split(subprocess.check_output(['llvm-config-18','--cxxflags','--ldflags','--libs','core','passes','irreader','bitwriter'],text=True));inc=['-I'+str(RT/'libbpf-include'),'-I'+str(ROOT/'kernel/tools/include/uapi'),'-I'+str(ROOT/'kernel/tools/lib'),'-I'+str(ROOT/'kernel/tools/include'),'-I'+str(ROOT)]
if a.stage=='build':
 # The earlier prototype's build reconstructs the exact baseline and inline
 # divider, reading the retained component in place. No full-image batch.
 if not (w/'inline.bc').exists():command('prior-build',['python3',HERE / '../sched-wide-digit-division/run.py','--out',out,'--stage','build'])
 for name in ['shape','controls']:command('product-'+name+'-build',['clang++-18','-O2',*flags,'-std=c++17',HERE/(name+'.cpp'),'-o',w/('product-'+name)])
 command('product-controls',[w/'product-controls'])
 for before,after in [('baseline','carry'),('inline','composed')]:
  command(after+'-shape',[w/'product-shape',w/(before+'.bc'),w/(after+'.bc')]);command(after+'-emit',['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',w/(after+'.bc'),'-o',w/(after+'.o')])
 command('product-math-build',['clang++-18','-target','bpf','-O2','-g','-fno-exceptions','-fno-rtti','-std=c++17',*inc,'-c',HERE/'direct.bpf.cpp','-o',w/'product-math.o'])
 command('product-math-legacy-compile',['clang++-18','-target','bpf','-O2','-g','-fno-exceptions','-fno-rtti','-std=c++17',*inc,'-emit-llvm','-c',HERE/'math.bpf.cpp','-o',w/'product-math.bc'])
 command('transformed-math-shape',[w/'product-shape',w/'product-math.bc',w/'transformed-math.bc']);command('transformed-math-emit',['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',w/'transformed-math.bc','-o',w/'transformed-math.o'])
 command('product-arithmetic-build',['clang++-18','-static','-O2','-std=c++17',*inc,HERE/'arithmetic.cpp',RT/'libbpf/libbpf.a','-lelf','-lz','-lzstd','-o',w/'product-arithmetic'])
 command('product-host-build',['clang++-18','-O2','-std=c++17',HERE/'host.cpp','-o',w/'product-host']);command('product-host',[w/'product-host'])
 (out/'product-ir-counts.csv.gz').write_bytes(gzip.compress(command('product-ir-counts',[w/'ir-counts',*[w/(f+'.bc') for f in ['baseline','carry','inline','composed']]])))
else:
 spec=importlib.util.spec_from_file_location('transport',ROOT/'experiments/rt-live/component_run.py');t=importlib.util.module_from_spec(spec);spec.loader.exec_module(t);image=RT/'coherent-substrate-image/arch/x86/boot/bzImage'
 if a.stage=='dump':
  t.guest(w/('product-dump-'+a.form),out/a.form,image,{'control':w/'dump',a.form+'.o':w/(a.form+'.o'),'fields.tsv':RT/'closed-component/fields.tsv'},'/control '+a.form+' > /output/control.log 2>&1\necho $? > /output/control.rc\n','dump');assert gzip.decompress((out/a.form/'dump/control.rc.gz').read_bytes()).strip()==b'0'
 else:
  t.guest(w/('product-math-'+a.form),out/('product-math-'+a.form),image,{'control':w/'product-arithmetic','math.o':w/('transformed-math.o' if a.form=='transformed' else 'product-math.o')},'/control '+a.form+' > /output/control.log 2>&1\necho $? > /output/control.rc\n','math');assert gzip.decompress((out/('product-math-'+a.form)/'math/control.rc.gz').read_bytes()).strip()==b'0'
print(a.stage,a.form,'complete; no timing')
