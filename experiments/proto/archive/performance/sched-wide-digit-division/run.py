#!/usr/bin/env python3
"""One focused scheduler arithmetic rewrite and ordinary KVM code dumps."""
from pathlib import Path
import argparse,gzip,hashlib,importlib.util,json,shlex,subprocess
HERE=Path(__file__).resolve().parent;ROOT=next(p for p in HERE.parents if (p / 'AGENTS.md').is_file());RT=ROOT/'.build/rt-scheduler-frontier-20261015-07';p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);p.add_argument('--stage',choices=['build','dump','context','context-all','switch','arithmetic'],required=True);p.add_argument('--form',default='baseline');a=p.parse_args();out=a.out.resolve();w=out/'work';w.mkdir(parents=True,exist_ok=True)
def command(name,args):
 args=list(map(str,args));r=subprocess.run(args,capture_output=True);(out/(name+'.log.gz')).write_bytes(gzip.compress(json.dumps(dict(argv=args,rc=r.returncode)).encode()+b'\n'+r.stdout+r.stderr));r.check_returncode();return r.stdout
flags=shlex.split(subprocess.check_output(['llvm-config-18','--cxxflags','--ldflags','--libs','core','passes','irreader','bitwriter','linker'],text=True));includes=['-I'+str(RT/'libbpf-include'),'-I'+str(ROOT/'kernel/tools/include/uapi'),'-I'+str(ROOT/'kernel/tools/lib'),'-I'+str(ROOT/'kernel/tools/include'),'-I'+str(ROOT)]
if a.stage=='build':
 for label,source in [('prepare',ROOT/'tools/componentizer/component_link/elf_prepare.cpp'),('scalar',ROOT/'tools/componentizer/idioms/shared_scalar_calls.cpp')]:command(label+'-build',['clang++-18','-shared','-fPIC','-O2',*flags,'-std=c++17',source,'-o',w/(label+'.so')])
 command('bind-build',['clang++-18','-O2',*flags,'-std=c++17',*includes,ROOT/'experiments/proto/archive/performance/sched-machine-path/bind.cpp',RT/'libbpf/libbpf.a','-lelf','-lz','-lzstd','-o',w/'bind'])
 original=RT/'closed-component/component-final.bc';command('bind',[w/'bind',original,RT/'coherent-substrate-image/vmlinux',w/'bound.bc']);command('share',['opt-18','-load-pass-plugin='+str(w/'scalar.so'),'-passes=ebpfos-share-scalar-calls,verify',w/'bound.bc','-o',w/'shared.bc']);command('baseline-lower',['opt-18','-load-pass-plugin='+str(w/'prepare.so'),'-passes=ebpfos-component-elf,verify',w/'shared.bc','-o',w/'baseline.bc'])
 command('helper-compile',['clang++-18','-target','bpf','-O2','-g','-ffreestanding','-fshort-wchar','-fno-exceptions','-fno-rtti','-std=c++17','-emit-llvm','-c',HERE/'helper.cpp','-o',w/'helper.bc'])
 command('shape-build',['clang++-18','-O2',*flags,'-std=c++17',*includes,HERE/'shape.cpp',RT/'libbpf/libbpf.a','-lelf','-lz','-lzstd','-o',w/'shape']);command('shape',[w/'shape',w/'baseline.bc',w/'helper.bc',w/'digits-unprepared.bc']);command('digits-lower',['opt-18','-load-pass-plugin='+str(w/'prepare.so'),'-passes=ebpfos-component-elf,verify',w/'digits-unprepared.bc','-o',w/'digits.bc'])
 command('inline-shape',[w/'shape',w/'baseline.bc',w/'helper.bc',w/'inline-unprepared.bc','inline']);command('inline-lower',['opt-18','-load-pass-plugin='+str(w/'prepare.so'),'-passes=ebpfos-component-elf,verify',w/'inline-unprepared.bc','-o',w/'inline.bc'])
 for form in ['baseline','digits','inline']:command(form+'-emit',['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',w/(form+'.bc'),'-o',w/(form+'.o')])
 for name in ['field_authority','field_authority_load']:command(name+'-build',['clang-18','-O2',*includes,'-c',ROOT/('tools/componentizer/idioms/'+name+'.c'),'-o',w/(name+'.o')])
 for name,source in [('dump',ROOT/'experiments/proto/archive/performance/sched-machine-path/dump.cpp'),('context',HERE/'context.cpp')]:command(name+'-build',['clang++-18','-static','-O2','-std=c++17',*includes,source,w/'field_authority.o',w/'field_authority_load.o',RT/'libbpf/libbpf.a','-lelf','-lz','-lzstd','-o',w/name])
 for name,args in [
  ('math-build',['clang++-18','-target','bpf','-O2','-g','-fno-exceptions','-fno-rtti','-std=c++17',*includes,'-c',HERE/'math.bpf.cpp','-o',w/'math.o']),
  ('arithmetic-build',['clang++-18','-static','-O2','-std=c++17',*includes,HERE/'arithmetic.cpp',RT/'libbpf/libbpf.a','-lelf','-lz','-lzstd','-o',w/'arithmetic']),
  ('host-build',['clang++-18','-O2','-std=c++17',HERE/'compare.cpp','-o',w/'compare']),
  ('host-check',[w/'compare']),
  ('model-build',['clang++-18','-O2','-std=c++17',HERE/'model.cpp','-o',w/'model']),
  ('model',[w/'model'])]:
  result=command(name,args)
  if name=='model':(out/'model.csv').write_bytes(result)
 command('ir-counts-build',['clang++-18','-O2',*flags,'-std=c++17',HERE/'ir_counts.cpp','-o',w/'ir-counts'])
 (out/'ir-counts.csv.gz').write_bytes(gzip.compress(command('ir-counts',[w/'ir-counts',*[w/(f+'.bc') for f in ['baseline','digits','inline']]])))
 rows=[]
 for path in [original,RT/'closed-component/fields.tsv',RT/'closed-component/entry-sites.json',RT/'coherent-substrate-image/vmlinux',RT/'coherent-substrate-image/arch/x86/boot/bzImage',*[w/(n+'.o') for n in ['baseline','digits','inline','math']]]:rows.append(dict(path=str(path.relative_to(ROOT)),bytes=path.stat().st_size,sha256=hashlib.sha256(path.read_bytes()).hexdigest()))
 (out/'identities.json.gz').write_bytes(gzip.compress(json.dumps(rows).encode()));print('built focused source rewrite; no new timing')
else:
 spec=importlib.util.spec_from_file_location('transport',ROOT/'experiments/rt-live/component_run.py');t=importlib.util.module_from_spec(spec);spec.loader.exec_module(t);image=RT/'coherent-substrate-image/arch/x86/boot/bzImage';fields=RT/'closed-component/fields.tsv'
 if a.stage=='dump':
  t.guest(w/('dump-'+a.form),out/a.form,image,{'control':w/'dump',a.form+'.o':w/(a.form+'.o'),'fields.tsv':fields},'/control '+a.form+' > /output/control.log 2>&1\necho $? > /output/control.rc\n','dump');assert gzip.decompress((out/a.form/'dump/control.rc.gz').read_bytes()).strip()==b'0'
 elif a.stage in ['context','context-all']:
  t.guest(w/(a.stage+'-guest'),out/a.stage,image,{'control':w/'context','fields.tsv':fields,**{form+'.o':w/(form+'.o') for form in ['baseline','digits','inline']}},'/control __checkparam_dl > /output/control.log 2>&1\necho $? > /output/control.rc\n','dump');assert gzip.decompress((out/a.stage/'dump/control.rc.gz').read_bytes()).strip()==b'0'
 elif a.stage=='switch':
  libraries=shlex.split(subprocess.check_output(['llvm-config-18','--link-static','--ldflags','--system-libs','--libs','support'],text=True));command('controller-build',['clang++-18','-static','-O2','-std=c++17','-DRT_ENTRY_CAPACITY=135',*includes,'-I/usr/lib/llvm-18/include',ROOT/'experiments/rt-live/native_switch.cpp',w/'field_authority.o',w/'field_authority_load.o',RT/'libbpf/libbpf.a',*libraries,'-lelf','-lz','-lzstd','-o',w/'controller']);command('switch',['python3',ROOT/'experiments/rt-live/entry_run.py','--work',w/'switch','--out',out/'switch','--image',image,'--object',w/(a.form+'.o'),'--fields',fields,'--sites',RT/'closed-component/entry-sites.json','--controller',w/'controller','--manager',RT/'function_entries.bpf.o','--observer',RT/'function_entries_observe-preempt.bpf.o','--scheduler-load',RT/'scheduler-load','--arm','compiled'])
 elif a.stage=='arithmetic':
  t.guest(w/('arithmetic-'+a.form+'-guest'),out/('arithmetic-'+a.form),image,{'control':w/'arithmetic','math.o':w/'math.o'},'/control '+a.form+' > /output/control.log 2>&1\necho $? > /output/control.rc\n','math');assert gzip.decompress((out/('arithmetic-'+a.form)/'math/control.rc.gz').read_bytes()).strip()==b'0'
 print(a.stage,a.form,'complete; no timing observers')
