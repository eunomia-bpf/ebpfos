#!/usr/bin/env python3
"""Focused normalization code and KVM evidence, with no timing commands."""
from pathlib import Path
import argparse,gzip,json,subprocess,shlex,importlib.util
HERE=Path(__file__).resolve().parent;ROOT=next(p for p in HERE.parents if (p / 'AGENTS.md').is_file());RT=ROOT/'.build/rt-scheduler-frontier-20261015-07'
p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);p.add_argument('--stage',choices=['build','dump','math','switch'],required=True);p.add_argument('--form',default='narrowed');a=p.parse_args();out=a.out.resolve();w=out/'work';w.mkdir(parents=True,exist_ok=True)
def command(name,args):
 args=list(map(str,args));r=subprocess.run(args,capture_output=True);(out/(name+'.log.gz')).write_bytes(gzip.compress(json.dumps(dict(argv=args,rc=r.returncode)).encode()+b'\n'+r.stdout+r.stderr));r.check_returncode();return r.stdout
flags=shlex.split(subprocess.check_output(['llvm-config-18','--cxxflags','--ldflags','--libs','core','passes','irreader','bitwriter'],text=True));inc=['-I'+str(RT/'libbpf-include'),'-I'+str(ROOT/'kernel/tools/include/uapi'),'-I'+str(ROOT/'kernel/tools/lib'),'-I'+str(ROOT/'kernel/tools/include'),'-I'+str(ROOT)]
if a.stage=='build':
 command('baseline-build',['python3',HERE / '../sched-wide-digit-division/run.py','--out',out,'--stage','build'])
 command('product-build',['clang++-18','-O2',*flags,'-std=c++17',HERE / '../sched-wide-product-carries/shape.cpp','-o',w/'product-shape'])
 command('normal-dump-build',['clang++-18','-static','-O2','-std=c++17',*inc,HERE/'dump.cpp',w/'field_authority.o',w/'field_authority_load.o',RT/'libbpf/libbpf.a','-lelf','-lz','-lzstd','-o',w/'normal-dump'])
 command('normal-helper-compile',['clang++-18','-target','bpf','-O2','-g','-ffreestanding','-fshort-wchar','-fno-exceptions','-fno-rtti','-std=c++17','-emit-llvm','-c',HERE/'helper.cpp','-o',w/'normal-helper.bc'])
 command('normal-shape',[w/'shape',w/'baseline.bc',w/'normal-helper.bc',w/'normal-unprepared.bc','inline']);command('normal-prepare',['opt-18','-load-pass-plugin='+str(w/'prepare.so'),'-passes=ebpfos-component-elf,verify',w/'normal-unprepared.bc','-o',w/'normal.bc'])
 for before,after in [('inline','composed'),('normal','narrowed')]:
  command(after+'-product',[w/'product-shape',w/(before+'.bc'),w/(after+'.bc')]);command(after+'-emit',['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',w/(after+'.bc'),'-o',w/(after+'.o')])
 command('normal-math-compile',['clang++-18','-target','bpf','-O2','-g','-fno-exceptions','-fno-rtti','-std=c++17',*inc,'-c',HERE/'math.bpf.cpp','-o',w/'normal-math.o'])
 command('normal-arithmetic-build',['clang++-18','-static','-O2','-std=c++17',*inc,HERE/'arithmetic.cpp',RT/'libbpf/libbpf.a','-lelf','-lz','-lzstd','-o',w/'normal-arithmetic'])
 command('normal-host-build',['clang++-18','-O2','-std=c++17',HERE/'host.cpp','-o',w/'normal-host']);command('normal-host',[w/'normal-host'])
 (out/'source-effects.csv.gz').write_bytes(gzip.compress(command('source-effects',[w/'ir-counts',w/'composed.bc',w/'narrowed.bc'])))
else:
 spec=importlib.util.spec_from_file_location('transport',ROOT/'experiments/rt-live/component_run.py');t=importlib.util.module_from_spec(spec);spec.loader.exec_module(t);image=RT/'coherent-substrate-image/arch/x86/boot/bzImage'
 if a.stage=='dump':
  t.guest(w/('dump-'+a.form),out/a.form,image,{'control':w/'normal-dump',a.form+'.o':w/(a.form+'.o'),'fields.tsv':RT/'closed-component/fields.tsv'},'/control '+a.form+' > /output/control.log 2>&1\necho $? > /output/control.rc\n','dump');assert gzip.decompress((out/a.form/'dump/control.rc.gz').read_bytes()).strip()==b'0'
 elif a.stage=='math':
  t.guest(w/('math-'+a.form),out/('math-'+a.form),image,{'control':w/'normal-arithmetic','math.o':w/('math.o' if a.form=='old' else 'normal-math.o')},'/control '+a.form+' > /output/control.log 2>&1\necho $? > /output/control.rc\n','math');assert gzip.decompress((out/('math-'+a.form)/'math/control.rc.gz').read_bytes()).strip()==b'0'
 else:command('switch',['python3',HERE / '../sched-wide-digit-division/run.py','--out',out,'--stage','switch','--form',a.form])
print(a.stage,a.form,'complete; no timing')
