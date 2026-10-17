#!/usr/bin/env python3
"""Select ordinary MOV32 in LLVM; verify/dump current RT objects, no timing."""
from pathlib import Path
import argparse,subprocess,shlex,gzip,json,struct,importlib.util
HERE=Path(__file__).resolve().parent;ROOT=next(p for p in HERE.parents if (p / 'AGENTS.md').is_file())
SDK=ROOT/'.build/rt-scheduler-frontier-20261015-07';RT=ROOT/'.build/rt-whole-scheduler-20261016-01/ondemand';IMAGE=RT/'image/arch/x86/boot/bzImage'
NAMES=['cputime_adjust','vruntime_eligible','post_init_entity_util_avg','effective_cpu_util']
p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);p.add_argument('--stage',choices=['build','dump','math','switch','readback'],required=True);p.add_argument('--form',choices=['native','base','move'],default='move');a=p.parse_args();out=a.out.resolve();w=out/'work';w.mkdir(parents=True,exist_ok=True)
def command(name,args):
 args=list(map(str,args));r=subprocess.run(args,capture_output=True);(out/(name+'.log.gz')).write_bytes(gzip.compress(json.dumps(dict(argv=args,rc=r.returncode)).encode()+b'\n'+r.stdout+r.stderr));r.check_returncode();return r.stdout
def executable(path):
 data=path.read_bytes();assert data[:6]==b'\x7fELF\x02\x01';offset=struct.unpack_from('<Q',data,40)[0];size,count,names=struct.unpack_from('<HHH',data,58);sections=[struct.unpack_from('<IIQQQQIIQQ',data,offset+i*size) for i in range(count)];strings=sections[names];strings=data[strings[4]:strings[4]+strings[5]]
 return {strings[s[0]:].split(b'\0',1)[0].decode():data[s[4]:s[4]+s[5]] for s in sections if s[2]&4}
def emit(label,source):
 command(label+'-direct',['llc-18','-mtriple=bpf','-mcpu=v4','-filetype=obj',source,'-o',w/(label+'-direct.o')])
 command(label+'-isel',['llc-18','-mtriple=bpf','-mcpu=v4','-stop-after=finalize-isel',source,'-o',w/(label+'-base.mir')])
 command(label+'-select',['llc-18','-mtriple=bpf','-mcpu=v4','-load',w/'move.so','-run-pass=proto-word-extract-move','-verify-machineinstrs',w/(label+'-base.mir'),'-o',w/(label+'-move.mir')])
 for form in ['base','move']:command(label+'-'+form+'-emit',['llc-18','-mtriple=bpf','-mcpu=v4','-start-after=finalize-isel','-verify-machineinstrs','-filetype=obj',w/(label+'-'+form+'.mir'),'-o',w/(label+'-'+form+'.o')])
 assert executable(w/(label+'-direct.o'))==executable(w/(label+'-base.o')),label+' MIR roundtrip changed executable sections'
if a.stage=='build':
 flags=shlex.split(subprocess.check_output(['llvm-config-18','--cxxflags','--ldflags','--libs','core','codegen'],text=True));inc=['-I'+str(SDK/'libbpf-include'),'-I'+str(ROOT/'kernel/tools/include/uapi'),'-I'+str(ROOT/'kernel/tools/lib'),'-I'+str(ROOT/'kernel/tools/include'),'-I'+str(ROOT)]
 command('pass-build',['clang++-18','-O2','-shared','-fPIC',*flags,'-std=c++17',HERE/'move.cpp','-o',w/'move.so'])
 for name in ['field_authority','field_authority_load']:command(name+'-build',['clang-18','-O2',*inc,'-c',ROOT/('tools/componentizer/idioms/'+name+'.c'),'-o',w/(name+'.o')])
 command('dump-build',['clang++-18','-static','-O2','-std=c++17',*inc,HERE/'dump.cpp',w/'field_authority.o',w/'field_authority_load.o',SDK/'libbpf/libbpf.a','-lelf','-lz','-lzstd','-o',w/'dump'])
 libraries=shlex.split(subprocess.check_output(['llvm-config-18','--link-static','--ldflags','--system-libs','--libs','support'],text=True))
 command('readback-build',['clang++-18','-static','-O2','-std=c++17','-DRT_ENTRY_CAPACITY=234','-DRT_INDEPENDENT_OBJECTS',*inc,'-I/usr/lib/llvm-18/include',HERE/'entry_readback.cpp',w/'field_authority.o',w/'field_authority_load.o',SDK/'libbpf/libbpf.a',*libraries,'-lelf','-lz','-lzstd','-o',w/'entry-readback'])
 command('values-build',['clang++-18','-static','-O2','-std=c++17',*inc,HERE/'values.cpp',SDK/'libbpf/libbpf.a','-lelf','-lz','-lzstd','-o',w/'values'])
 prepared=json.loads(gzip.decompress((ROOT/'results/rt-ondemand-20261016-01/units/functions.json.gz').read_bytes()));selected=[]
 for name in NAMES:
  row=next(x for x in prepared if x['function']==name);assert row['status']=='emitted';component=Path(row['object']).parent;emit(name,component/'component-final.bc');selected.append(row)
 (out/'selected-inputs.json.gz').write_bytes(gzip.compress(json.dumps(selected).encode()))
 command('values-ir',['clang++-18','-target','bpf','-mcpu=v4','-O2','-g','-std=c++17','-fno-exceptions','-fno-rtti',*inc,'-emit-llvm','-c',HERE/'values.bpf.cpp','-o',w/'values.bc']);emit('values',w/'values.bc')
 command('controls',['python3',HERE/'controls.py','--out',out])
else:
 spec=importlib.util.spec_from_file_location('transport',ROOT/'experiments/rt-live/component_run.py');t=importlib.util.module_from_spec(spec);spec.loader.exec_module(t)
 if a.stage=='dump':
  rows=json.loads(gzip.decompress((out/'selected-inputs.json.gz').read_bytes()));files={'control':w/'dump'};launch=''
  for row in rows:
   name=row['function'];files[name+'.fields.tsv']=Path(row['fields'])
   for form in ['base','move']:
    key=name+'-'+form;files[key+'.o']=w/(key+'.o');launch+='mkdir -p /output/'+key+'\n/control '+key+' '+name+' /'+name+'.fields.tsv > /output/'+key+'/control.log 2>&1\necho $? > /output/'+key+'/control.rc\n'
  t.guest(w/'dump-guest',out/'dump',IMAGE,files,launch,'dump')
  for name in NAMES:
   for form in ['base','move']:assert gzip.decompress((out/'dump/dump'/(name+'-'+form)/'control.rc.gz').read_bytes()).strip()==b'0'
 elif a.stage=='math':
  t.guest(w/('math-'+a.form),out/('math-'+a.form),IMAGE,{'control':w/'values','values.o':w/('values-'+('base' if a.form=='native' else a.form)+'.o')},'/control '+a.form+' > /output/control.log 2>&1\necho $? > /output/control.rc\n','math');assert gzip.decompress((out/('math-'+a.form)/'math/control.rc.gz').read_bytes()).strip()==b'0'
 else:
  rows=json.loads(gzip.decompress((out/'selected-inputs.json.gz').read_bytes()));files={'controller':w/'entry-readback' if a.stage=='readback' else RT/'controller','manager.o':RT/'manager.o','workload':ROOT/'experiments/rt-live/workload.sh','scheduler-load':SDK/'scheduler-load'}
  for i,row in enumerate(rows):
   files[f'f{i}.o']=w/(row['function']+'-move.o');files[f'f{i}.tsv']=Path(row['fields']);row['object']=f'/f{i}.o';row['fields']=f'/f{i}.tsv'
  (w/'functions.json').write_text(json.dumps(rows));files['functions.json']=w/'functions.json';launch='/bin/busybox --install -s /bin\nmkdir -p /tmp\nRT_CPU_HOTPLUG=1 /controller /functions.json /manager.o compiled > /output/controller.log 2>&1\necho $? > /output/controller.rc\n'
  label='readback' if a.stage=='readback' else 'switch';t.guest(w/(label+'-guest'),out/label,IMAGE,files,launch,label);assert gzip.decompress((out/label/label/'controller.rc.gz').read_bytes()).strip()==b'0'
print(a.stage,a.form,'complete; no timings')
