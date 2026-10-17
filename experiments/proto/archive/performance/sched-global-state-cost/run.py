#!/usr/bin/env python3
"""Build measured compiler forms and run bounded, separate KVM timing guests."""
from pathlib import Path
import argparse,gzip,importlib.util,json,shlex,subprocess,traceback
HERE=Path(__file__).resolve().parent;ROOT=next(p for p in HERE.parents if (p / 'AGENTS.md').is_file());RT=ROOT/'.build/rt-scheduler-frontier-20261015-07'
p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);p.add_argument('--inputs',type=Path,default=RT/'context-component');p.add_argument('--vmlinux',type=Path,default=RT/'image-03/vmlinux');p.add_argument('--stage',choices=['build','variants','controls','native','compiled','checks','divide','paired','context'],required=True);a=p.parse_args();out=a.out.resolve();out.mkdir(parents=True,exist_ok=True);w=out/'work';w.mkdir(exist_ok=True);attempts=out/'attempts';attempts.mkdir(exist_ok=True);label='%02d-%s'%(len(list(attempts.iterdir()))+1,a.stage);raw=attempts/label;raw.mkdir()
def pack(p,b):p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(gzip.compress(b))
def command(label,args):
 args=list(map(str,args));q=subprocess.run(args,capture_output=True);pack(raw/(label+'.log.gz'),json.dumps(dict(argv=args,rc=q.returncode)).encode()+b'\n'+q.stdout+q.stderr);q.check_returncode();return q.stdout
try:
 for f in HERE.iterdir():
  if f.is_file():pack(raw/(f.name+'.gz'),f.read_bytes())
 if a.stage=='build':
  import hashlib
  rows=[]
  for name in ['component-final.bc','component.o','fields.tsv','native-abi.json','entry-sites.json']:
   source=a.inputs/name;data=source.read_bytes();(w/name).write_bytes(data);rows.append(dict(path=str(source),bytes=len(data),sha256=hashlib.sha256(data).hexdigest()))
  pack(out/'borrowed-derived.json.gz',json.dumps(rows).encode());names=['effective_cpu_util','idle_cpu','dl_bw_visited','cpu_idle_poll_ctrl','sched_update_scaling','update_max_interval'];(w/'names.txt').write_text(''.join(str(i)+' '+name+'\n' for i,name in enumerate(names)))
  flags=shlex.split(command('flags',['llvm-config-18','--cxxflags','--ldflags','--system-libs','--libs','all']).decode());inc=['-I',RT/'libbpf-include','-I',ROOT/'kernel/tools/lib','-I',ROOT/'kernel/tools/include/uapi'];lib=RT/'libbpf/libbpf.a'
  command('inspect-build',['clang++-18',*flags,'-O2','-std=c++17',*inc,HERE/'inspect.cpp',lib,'-lelf','-lz','-lzstd','-o',w/'inspect']);command('inspect',[w/'inspect',w/'component-final.bc',a.vmlinux,w/'names.txt',w])
  for name in ['field_authority','field_authority_load']:command(name+'-build',['clang-18','-O2',*inc,'-I',ROOT/'kernel/tools/include','-c',ROOT/('tools/componentizer/idioms/'+name+'.c'),'-o',w/(name+'.o')])
  for name in ['control','paired','context']:command(name+'-build',['clang++-18','-static','-O2','-std=c++17',*inc,'-I',w,'-I',ROOT,HERE/(name+'.cpp'),w/'field_authority.o',w/'field_authority_load.o',lib,'-lelf','-lz','-lzstd','-o',w/name])
  print(label+' setup built');raise SystemExit(0)
 if a.stage=='controls':
  flags=shlex.split(command('flags',['llvm-config-18','--cxxflags','--ldflags','--system-libs','--libs','all']).decode());command('check-build',['clang++-18',*flags,'-O2','-std=c++17',HERE/'check.cpp','-o',w/'check']);pack(out/'controls.log.gz',command('controls',[w/'check',w/'component-final.bc']));print(label+' controls passed');raise SystemExit(0)
 if a.stage=='variants':
  flags=shlex.split(command('flags',['llvm-config-18','--cxxflags','--ldflags','--system-libs','--libs','all']).decode());command('build',['clang++-18',*flags,'-O2','-std=c++17','-I',RT/'libbpf-include','-I',ROOT/'kernel/tools/lib','-I',ROOT/'kernel/tools/include/uapi',HERE/'shape.cpp',RT/'libbpf/libbpf.a','-lelf','-lz','-lzstd','-o',w/'shape'])
  for form in ['clean','checks','divide']:
   command(form+'-shape',[w/'shape',w/'component-final.bc',w/'names.txt',form,w/(form+'.bc')]);command(form+'-emit',['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',w/(form+'.bc'),'-o',w/(form+'.o')])
  print(label+' compiler variants ready');raise SystemExit(0)
 helper=ROOT/'experiments/rt-live/component_run.py';spec=importlib.util.spec_from_file_location('transport',helper);t=importlib.util.module_from_spec(spec);spec.loader.exec_module(t);body=helper.read_text().replace('for attempt in 1 2 3 4 5 6 7 8 9 10; do','for attempt in $(/bin/busybox seq 1 60); do').replace('tsc=reliable init=/init','tsc=reliable maxcpus=1 init=/init');exec(compile(body,str(helper),'exec'),t.__dict__);pack(raw/'transport.py.gz',body.encode());image=Path(json.loads(gzip.decompress((out/'measurement-image.json.gz').read_bytes()))['image'])/'arch/x86/boot/bzImage';form='component' if a.stage in ['native','compiled'] else a.stage
 files={'control':w/'control','component.o':w/(form+'.o'),'fields.tsv':w/'fields.tsv'};launch='echo 0 > /proc/sys/kernel/bpf_stats_enabled\n/bin/busybox taskset -c 0 /control '+('native' if a.stage=='native' else 'compiled')+' > /output/control.txt 2> /output/control.log\necho $? > /output/control.rc\n'
 if a.stage=='paired':files={'control':w/'paired','component.o':w/'component.o','checks.o':w/'checks.o','divide.o':w/'divide.o','fields.tsv':w/'fields.tsv'};launch='echo 0 > /proc/sys/kernel/bpf_stats_enabled\n/bin/busybox taskset -c 0 /control > /output/control.txt 2> /output/control.log\necho $? > /output/control.rc\n'
 if a.stage=='context':files={'control':w/'context','component.o':w/'component.o','checks.o':w/'checks.o','divide.o':w/'divide.o','fields.tsv':w/'fields.tsv'};launch='/control __checkparam_dl > /output/control.txt 2> /output/control.log\necho $? > /output/control.rc\n'
 t.guest(w,raw,image,files,launch,label)
 rc=gzip.decompress((raw/label/'control.rc.gz').read_bytes()).strip();print(label+' guest rc='+rc.decode());assert rc==b'0','failure retained; no timing credited for a refused form'
except BaseException as e:
 if isinstance(e,SystemExit) and e.code==0:raise
 pack(raw/'failure.log.gz',traceback.format_exc().encode());raise
