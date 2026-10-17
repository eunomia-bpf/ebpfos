#!/usr/bin/env python3
"""Compose existing C++ arithmetic rules and MOV32 on current RT units; no timing."""
from pathlib import Path
import argparse,subprocess,shlex,gzip,json,importlib.util,struct
HERE=Path(__file__).resolve().parent;ROOT=next(p for p in HERE.parents if (p / 'AGENTS.md').is_file());SDK=ROOT/'.build/rt-scheduler-frontier-20261015-07';RT=ROOT/'.build/rt-whole-scheduler-20261016-01/ondemand';PRIOR=HERE / '../sched-word-extraction-width'
p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);p.add_argument('--stage',choices=['build','dump','dump-late','dump-allocated','math','switch','inspect','late'],required=True);p.add_argument('--form',default='move');a=p.parse_args();out=a.out.resolve();w=out/'work';w.mkdir(parents=True,exist_ok=True)
def command(name,args):
 args=list(map(str,args));r=subprocess.run(args,capture_output=True);(out/(name+'.log.gz')).write_bytes(gzip.compress(json.dumps(dict(argv=args,rc=r.returncode)).encode()+b'\n'+r.stdout+r.stderr));r.check_returncode();return r.stdout
flags=shlex.split(subprocess.check_output(['llvm-config-18','--cxxflags','--ldflags','--libs','core','passes','irreader','bitwriter','linker'],text=True));inc=['-I'+str(SDK/'libbpf-include'),'-I'+str(ROOT/'kernel/tools/include/uapi'),'-I'+str(ROOT/'kernel/tools/lib'),'-I'+str(ROOT/'kernel/tools/include'),'-I'+str(ROOT)]
def emit(label,source,select=False):
 command(label+'-direct',['llc-18','-mtriple=bpf','-mcpu=v4','-filetype=obj',source,'-o',w/(label+'.o')])
 if select:
  command(label+'-isel',['llc-18','-mtriple=bpf','-mcpu=v4','-stop-after=finalize-isel',source,'-o',w/(label+'.mir')])
  command(label+'-select',['llc-18','-mtriple=bpf','-mcpu=v4','-load',w/'move.so','-run-pass=proto-word-extract-move','-verify-machineinstrs',w/(label+'.mir'),'-o',w/(label+'-move.mir')])
  for suffix in ['','-move']:command(label+suffix+'-emit',['llc-18','-mtriple=bpf','-mcpu=v4','-start-after=finalize-isel','-verify-machineinstrs','-filetype=obj',w/(label+suffix+'.mir'),'-o',w/(label+suffix+'-restart.o')])
if a.stage=='build':
 for label,source in [('compose',HERE/'compose.cpp'),('divide',HERE / '../sched-wide-digit-division/shape.cpp'),('effects',HERE/'effects.cpp')]:command(label+'-build',['clang++-18','-O2',*flags,'-std=c++17',*inc,source,SDK/'libbpf/libbpf.a','-lelf','-lz','-lzstd','-o',w/label])
 command('prepare-build',['clang++-18','-shared','-fPIC','-O2',*flags,'-std=c++17',ROOT/'tools/componentizer/component_link/elf_prepare.cpp','-o',w/'prepare.so'])
 command('move-build',['clang++-18','-shared','-fPIC','-O2',*flags,'-std=c++17',PRIOR/'move.cpp','-o',w/'move.so'])
 for label in ['field_authority','field_authority_load']:command(label+'-build',['clang-18','-O2',*inc,'-c',ROOT/('tools/componentizer/idioms/'+label+'.c'),'-o',w/(label+'.o')])
 command('dump-build',['clang++-18','-static','-O2','-std=c++17',*inc,PRIOR/'dump.cpp',w/'field_authority.o',w/'field_authority_load.o',SDK/'libbpf/libbpf.a','-lelf','-lz','-lzstd','-o',w/'dump'])
 command('helper-build',['clang++-18','-target','bpf','-mcpu=v4','-O2','-g','-ffreestanding','-fshort-wchar','-fno-exceptions','-fno-rtti','-std=c++17','-emit-llvm','-c',HERE / '../sched-division-normalization/helper.cpp','-o',w/'helper.bc'])
 command('helper-shape',[w/'compose','helper',w/'helper.bc',w/'helper-shared.bc'])
 prepared=json.loads((RT/'guest-full.json').read_text());retained=json.loads(gzip.decompress((RT/'ready-manifest.json.gz').read_bytes()));selected=[]
 for name in ['cputime_adjust','vruntime_eligible']:
  row=next(x.copy() for x in prepared if x['function']==name);assert row['status']=='emitted';unit=next(x for x in retained if x['function']==name);component=RT/'units'/str(unit['id'])/'component';row['object']=str(component/'component.o');row['fields']=str(component/'fields.tsv');selected.append(row);source=component/'component-final.bc';emit(name+'-base',source)
  if name=='cputime_adjust':
   command('divide-shape',[w/'divide',source,w/'helper-shared.bc',w/(name+'-unprepared.bc'),'inline'])
   command('divide-prepare',['opt-18','-load-pass-plugin='+str(w/'prepare.so'),'-passes=ebpfos-component-elf,verify',w/(name+'-unprepared.bc'),'-o',w/(name+'-preproduct.bc')]);source=w/(name+'-preproduct.bc')
  command(name+'-compose',[w/'compose','source',source,w/(name+'-composed.bc')]);emit(name+'-composed',w/(name+'-composed.bc'),True)
 (out/'selected-inputs.json.gz').write_bytes(gzip.compress(json.dumps(selected).encode()))
 # The same helper/header operations, complete quotient AND remainder.
 command('math-ir',['clang++-18','-target','bpf','-mcpu=v4','-O2','-g','-fno-exceptions','-fno-rtti','-std=c++17',*inc,'-emit-llvm','-c',HERE / '../sched-division-normalization/math.bpf.cpp','-o',w/'math-base.bc'])
 command('math-shared',[w/'compose','helper',w/'math-base.bc',w/'math-shared.bc']);command('math-reuse',[w/'compose','source',w/'math-shared.bc',w/'math-composed.bc']);emit('math-composed',w/'math-composed.bc',True)
 command('arithmetic-build',['clang++-18','-static','-O2','-std=c++17',*inc,HERE/'arithmetic.cpp',SDK/'libbpf/libbpf.a','-lelf','-lz','-lzstd','-o',w/'arithmetic'])
elif a.stage=='late':
 command('late-build',['clang++-18','-shared','-fPIC','-O2',*flags,'-std=c++17',HERE/'late.cpp','-o',w/'late.so'])
 for label in ['cputime_adjust-composed','vruntime_eligible-composed','math-composed']:
  command(label+'-allocated',['llc-18','-mtriple=bpf','-mcpu=v4','-stop-after=virtregrewriter',w/(label+'.bc'),'-o',w/(label+'-allocated.mir')])
  command(label+'-late-select',['llc-18','-mtriple=bpf','-mcpu=v4','-load',w/'late.so','-run-pass=proto-late-word-move','-verify-machineinstrs',w/(label+'-allocated.mir'),'-o',w/(label+'-late.mir')])
  for suffix in ['allocated','late']:command(label+'-'+suffix+'-emit',['llc-18','-mtriple=bpf','-mcpu=v4','-start-after=virtregrewriter','-verify-machineinstrs','-filetype=obj',w/(label+'-'+suffix+'.mir'),'-o',w/(label+'-'+suffix+'.o')])
 command('late-controls',['python3',HERE/'controls.py','--out',out])
elif a.stage=='inspect':
 libraries=shlex.split(subprocess.check_output(['llvm-config-18','--link-static','--ldflags','--system-libs','--libs','support'],text=True))
 command('readback-build',['clang++-18','-static','-O2','-std=c++17','-DRT_ENTRY_CAPACITY=234','-DRT_INDEPENDENT_OBJECTS',*inc,'-I/usr/lib/llvm-18/include',PRIOR/'entry_readback.cpp',w/'field_authority.o',w/'field_authority_load.o',SDK/'libbpf/libbpf.a',*libraries,'-lelf','-lz','-lzstd','-o',w/'readback'])
 command('effects-build',['clang++-18','-O2',*flags,'-std=c++17',HERE/'effects.cpp','-o',w/'effects'])
 rows=json.loads(gzip.decompress((out/'selected-inputs.json.gz').read_bytes()))
 (out/'source-effects.csv.gz').write_bytes(gzip.compress(command('source-effects',[w/'effects',*[q for row in rows for q in [Path(row['object']).parent/'component-final.bc',w/(row['function']+'-composed.bc')]]])))
else:
 spec=importlib.util.spec_from_file_location('transport',ROOT/'experiments/rt-live/component_run.py');t=importlib.util.module_from_spec(spec);spec.loader.exec_module(t);image=RT/'image/arch/x86/boot/bzImage'
 if a.stage in ['dump','dump-late','dump-allocated']:
  rows=json.loads(gzip.decompress((out/'selected-inputs.json.gz').read_bytes()));files={'control':w/'dump'};launch=''
  for row in rows:
   name=row['function'];files[name+'.tsv']=Path(row['fields'])
   for form,suffix in ([('base','base'),('composed','composed'),('move','composed-move-restart')] if a.stage=='dump' else [('late','composed-late')] if a.stage=='dump-late' else [('allocated','composed-allocated')]):
    label=name+'-'+form;files[label+'.o']=w/(name+'-'+suffix+'.o');launch+='mkdir -p /output/'+label+'\n/control '+label+' '+name+' /'+name+'.tsv > /output/'+label+'/control.log 2>&1\necho $? > /output/'+label+'/control.rc\n'
  t.guest(w/(a.stage+'-guest'),out/a.stage,image,files,launch,'dump')
 elif a.stage=='math':
  object=w/('math-composed'+('-move-restart' if a.form=='move' else '-late' if a.form=='late' else '')+'.o');t.guest(w/('math-'+a.form),out/('math-'+a.form),image,{'control':w/'arithmetic','math.o':object},'/control '+a.form+' > /output/control.log 2>&1\necho $? > /output/control.rc\n','math')
 else:
  rows=json.loads(gzip.decompress((out/'selected-inputs.json.gz').read_bytes()));files={'controller':w/'readback','manager.o':RT/'manager.o','workload':ROOT/'experiments/rt-live/workload.sh','scheduler-load':SDK/'scheduler-load'}
  for i,row in enumerate(rows):files[f'f{i}.o']=w/(row['function']+'-composed-late.o');files[f'f{i}.tsv']=Path(row['fields']);row['object']=f'/f{i}.o';row['fields']=f'/f{i}.tsv'
  manifest=w/'manifest.json';manifest.write_text(json.dumps(rows));files['manifest.json']=manifest;t.guest(w/'switch-guest',out/'switch',image,files,'/bin/busybox --install -s /bin\nmkdir -p /tmp\nRT_CPU_HOTPLUG=1 /controller /manifest.json /manager.o compiled > /output/controller.log 2>&1\necho $? > /output/controller.rc\n','switch')
print(a.stage,a.form,'complete; no timing')
