#!/usr/bin/env python3
"""Build focused linked forms and dump normal admitted code; no timings."""
from pathlib import Path
import argparse,gzip,hashlib,importlib.util,json,subprocess,shlex
HERE=Path(__file__).resolve().parent;ROOT=next(p for p in HERE.parents if (p / 'AGENTS.md').is_file());RT=ROOT/'.build/rt-scheduler-frontier-20261015-07';p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);p.add_argument('--stage',choices=['build','dump','context','switch'],required=True);p.add_argument('--form',default='baseline');p.add_argument('--baseline-revision',default='6fa6faefd');a=p.parse_args();out=a.out.resolve();w=out/'work';w.mkdir(parents=True,exist_ok=True)
def command(name,args):
 args=list(map(str,args));r=subprocess.run(args,capture_output=True);(out/(name+'.log.gz')).write_bytes(gzip.compress(json.dumps(dict(argv=args,rc=r.returncode)).encode()+b'\n'+r.stdout+r.stderr));r.check_returncode();return r.stdout
flags=shlex.split(subprocess.check_output(['llvm-config-18','--cxxflags','--ldflags','--libs','core','passes','irreader','bitwriter'],text=True));includes=['-I'+str(RT/'libbpf-include'),'-I'+str(ROOT/'kernel/tools/include/uapi'),'-I'+str(ROOT/'kernel/tools/lib'),'-I'+str(ROOT/'kernel/tools/include'),'-I'+str(ROOT)]
if a.stage=='build':
 # Read retained small component IR and matching image in place.
 original=RT/'closed-component/component-final.bc';baseline=command('baseline-source',['git','show',a.baseline_revision+':tools/componentizer/component_link/elf_prepare.cpp']);(w/'baseline-prepare.cpp').write_bytes(baseline)
 for label,source in [('baseline',w/'baseline-prepare.cpp'),('prepare',ROOT/'tools/componentizer/component_link/elf_prepare.cpp'),('scalar',ROOT/'tools/componentizer/idioms/shared_scalar_calls.cpp')]:
  command(label+'-build',['clang++-18','-shared','-fPIC','-O2',*flags,'-std=c++17','-I'+str(ROOT/'tools/componentizer/component_link'),source,'-o',w/(label+'.so')])
 for form,plugin in [('baseline','baseline'),('ordered','prepare')]:command(form+'-lower',['opt-18','-load-pass-plugin='+str(w/(plugin+'.so')),'-passes=ebpfos-component-elf,verify',original,'-o',w/(form+'.bc')])
 command('bind-build',['clang++-18','-O2',*flags,'-std=c++17',*includes,ROOT/'experiments/proto/archive/performance/sched-machine-path/bind.cpp',RT/'libbpf/libbpf.a','-lelf','-lz','-lzstd','-o',w/'bind'])
 command('bind',[w/'bind',original,RT/'coherent-substrate-image/vmlinux',w/'bound.bc'])
 command('composed-lower',['opt-18','-load-pass-plugin='+str(w/'scalar.so'),'-load-pass-plugin='+str(w/'prepare.so'),'-passes=ebpfos-share-scalar-calls,ebpfos-component-elf,verify',w/'bound.bc','-o',w/'composed.bc'])
 for form in ['baseline','ordered','composed']:command(form+'-emit',['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',w/(form+'.bc'),'-o',w/(form+'.o')])
 for name in ['field_authority','field_authority_load']:command(name+'-build',['clang-18','-O2',*includes,'-c',ROOT/('tools/componentizer/idioms/'+name+'.c'),'-o',w/(name+'.o')])
 for name,source in [('dump',ROOT/'experiments/proto/archive/performance/sched-machine-path/dump.cpp'),('context',HERE/'context.cpp')]:command(name+'-build',['clang++-18','-static','-O2','-std=c++17',*includes,source,w/'field_authority.o',w/'field_authority_load.o',RT/'libbpf/libbpf.a','-lelf','-lz','-lzstd','-o',w/name])
 rows=[]
 for path in [original,RT/'closed-component/fields.tsv',RT/'closed-component/entry-sites.json',RT/'coherent-substrate-image/vmlinux',RT/'coherent-substrate-image/arch/x86/boot/bzImage',*[w/(n+'.o') for n in ['baseline','ordered','composed']]]:
  rows.append(dict(path=str(path.relative_to(ROOT)),bytes=path.stat().st_size,sha256=hashlib.sha256(path.read_bytes()).hexdigest()))
 (out/'identities.json.gz').write_bytes(gzip.compress(json.dumps(rows).encode()));print('built3 forms;no canonical input copies or timings')
else:
 helper=ROOT/'experiments/rt-live/component_run.py';spec=importlib.util.spec_from_file_location('transport',helper);t=importlib.util.module_from_spec(spec);spec.loader.exec_module(t);image=RT/'coherent-substrate-image/arch/x86/boot/bzImage';fields=RT/'closed-component/fields.tsv'
 if a.stage=='dump':
  files={'control':w/'dump',a.form+'.o':w/(a.form+'.o'),'fields.tsv':fields};t.guest(w/('dump-'+a.form),out/a.form,image,files,'/control '+a.form+' > /output/control.log 2>&1\necho $? > /output/control.rc\n','dump');assert gzip.decompress((out/a.form/'dump/control.rc.gz').read_bytes()).strip()==b'0'
 elif a.stage=='context':
  files={'control':w/'context','fields.tsv':fields,**{form+'.o':w/(form+'.o') for form in ['baseline','ordered','composed']}};t.guest(w/'context-guest',out/'context',image,files,'/control __checkparam_dl > /output/control.log 2>&1\necho $? > /output/control.rc\n','dump');assert gzip.decompress((out/'context/dump/control.rc.gz').read_bytes()).strip()==b'0'
 elif a.stage=='switch':
  libraries=shlex.split(subprocess.check_output(['llvm-config-18','--link-static','--ldflags','--system-libs','--libs','support'],text=True));command('controller-build',['clang++-18','-static','-O2','-std=c++17','-DRT_ENTRY_CAPACITY=135',*includes,'-I/usr/lib/llvm-18/include',ROOT/'experiments/rt-live/native_switch.cpp',w/'field_authority.o',w/'field_authority_load.o',RT/'libbpf/libbpf.a',*libraries,'-lelf','-lz','-lzstd','-o',w/'controller'])
  command('switch',['python3',ROOT/'experiments/rt-live/entry_run.py','--work',w/'switch','--out',out/'switch','--image',image,'--object',w/'composed.o','--fields',fields,'--sites',RT/'closed-component/entry-sites.json','--controller',w/'controller','--manager',RT/'function_entries.bpf.o','--observer',RT/'function_entries_observe-preempt.bpf.o','--scheduler-load',RT/'scheduler-load','--arm','compiled'])
 print(a.stage,a.form,'complete;zero timing observers')
