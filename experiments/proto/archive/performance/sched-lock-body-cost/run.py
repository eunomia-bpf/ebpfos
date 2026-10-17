#!/usr/bin/env python3
"""Freeze RT's derived component and run separate diagnostic KVM arms."""
from pathlib import Path
import argparse,gzip,hashlib,importlib.util,json,shlex,subprocess,traceback
HERE=Path(__file__).resolve().parent;ROOT=next(p for p in HERE.parents if (p / 'AGENTS.md').is_file());RT=ROOT/'.build/rt-scheduler-frontier-20261015-07'
p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);p.add_argument('--inputs',type=Path,default=RT/'closed-component');p.add_argument('--vmlinux',type=Path,default=RT/'coherent-substrate-image/vmlinux');p.add_argument('--stage',choices=['build','forms','native','compiled','context'],required=True);a=p.parse_args();out=a.out.resolve();out.mkdir(parents=True,exist_ok=True);w=out/'work';w.mkdir(exist_ok=True);attempts=out/'attempts';attempts.mkdir(exist_ok=True);label='%02d-%s'%(len(list(attempts.iterdir()))+1,a.stage);raw=attempts/label;raw.mkdir()
def pack(p,b):p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(gzip.compress(b))
def command(label,args):
 args=list(map(str,args));q=subprocess.run(args,capture_output=True);pack(raw/(label+'.log.gz'),json.dumps(dict(argv=args,rc=q.returncode)).encode()+b'\n'+q.stdout+q.stderr);q.check_returncode();return q.stdout
try:
 for f in HERE.iterdir():
  if f.is_file():pack(raw/(f.name+'.gz'),f.read_bytes())
 if a.stage=='build':
  rows=[]
  for name in ['component-final.bc','component.o','fields.tsv','native-abi.json','entry-sites.json']:
   source=a.inputs/name;data=source.read_bytes();(w/name).write_bytes(data);rows.append(dict(path=str(source),bytes=len(data),sha256=hashlib.sha256(data).hexdigest()))
  pack(out/'borrowed-derived.json.gz',json.dumps(rows).encode())
  flags=shlex.split(command('flags',['llvm-config-18','--cxxflags','--ldflags','--system-libs','--libs','all']).decode());inc=['-I',RT/'libbpf-include','-I',ROOT/'kernel/tools/lib','-I',ROOT/'kernel/tools/include/uapi'];lib=RT/'libbpf/libbpf.a'
  for name in ['inspect']:command(name+'-build',['clang++-18',*flags,'-O2','-std=c++17',*inc,HERE/(name+'.cpp'),lib,'-lelf','-lz','-lzstd','-o',w/name])
  (w/'names.txt').write_text('0 raw_spin_rq_lock_nested\n1 raw_spin_rq_trylock\n2 double_rq_lock\n3 __cond_resched_lock\n4 task_prio\n')
  command('inspect',[w/'inspect',w/'component-final.bc',a.vmlinux,w/'names.txt',w])
  (w/'base.bc').write_bytes((w/'component-final.bc').read_bytes());(w/'base.o').write_bytes((w/'component.o').read_bytes())
  for name in ['field_authority','field_authority_load']:command(name+'-build',['clang-18','-O2',*inc,'-I',ROOT/'kernel/tools/include','-c',ROOT/('tools/componentizer/idioms/'+name+'.c'),'-o',w/(name+'.o')])
  for name in ['control','context']:command(name+'-build',['clang++-18','-static','-O2','-std=c++17',*inc,'-I',w,'-I',ROOT,HERE/(name+'.cpp'),w/'field_authority.o',w/'field_authority_load.o',lib,'-lelf','-lz','-lzstd','-o',w/name])
  print(label+' complete derived inputs built');raise SystemExit(0)
 if a.stage=='forms':
  flags=shlex.split(command('flags',['llvm-config-18','--cxxflags','--ldflags','--system-libs','--libs','all']).decode());inc=['-I',RT/'libbpf-include','-I',ROOT/'kernel/tools/lib','-I',ROOT/'kernel/tools/include/uapi'];lib=RT/'libbpf/libbpf.a'
  command('shape-build',['clang++-18',*flags,'-O2','-std=c++17',*inc,HERE/'shape.cpp',lib,'-lelf','-lz','-lzstd','-o',w/'shape'])
  for form in ['select','boolean','combined']:
   shape=command(form+'-shape',[w/'shape',w/'component-final.bc',form,w/(form+'.bc')]);pack(raw/(form+'-shape.csv.gz'),shape);command(form+'-emit',['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',w/(form+'.bc'),'-o',w/(form+'.o')])
  for name in ['control','context']:command(name+'-build',['clang++-18','-static','-O2','-std=c++17',*inc,'-I',w,'-I',ROOT,HERE/(name+'.cpp'),w/'field_authority.o',w/'field_authority_load.o',lib,'-lelf','-lz','-lzstd','-o',w/name])
  print(label+' compiler forms built');raise SystemExit(0)
 helper=ROOT/'experiments/rt-live/component_run.py';spec=importlib.util.spec_from_file_location('transport',helper);t=importlib.util.module_from_spec(spec);spec.loader.exec_module(t);body=helper.read_text().replace('for attempt in 1 2 3 4 5 6 7 8 9 10; do','for attempt in $(/bin/busybox seq 1 60); do').replace('tsc=reliable init=/init','tsc=reliable maxcpus=1 init=/init');exec(compile(body,str(helper),'exec'),t.__dict__);pack(raw/'transport.py.gz',body.encode());image=Path(json.loads(gzip.decompress((out/'measurement-image.json.gz').read_bytes()))['image'])/'arch/x86/boot/bzImage'
 files={'control':w/('context' if a.stage=='context' else 'control'),'fields.tsv':w/'fields.tsv'}|{f+'.o':w/(f+'.o') for f in ['base','select','boolean','combined']};launch='echo 0 > /proc/sys/kernel/bpf_stats_enabled\n/bin/busybox taskset -c 0 /control '+('compiled combined' if a.stage=='combined' else a.stage)+' > /output/control.txt 2> /output/control.log\necho $? > /output/control.rc\n'
 if a.stage=='context':launch='/control __checkparam_dl > /output/control.txt 2> /output/control.log\necho $? > /output/control.rc\n'
 t.guest(w,raw,image,files,launch,label)
 rc=gzip.decompress((raw/label/'control.rc.gz').read_bytes()).strip();print(label+' guest rc='+rc.decode());assert rc==b'0','failure retained'
except BaseException as e:
 if isinstance(e,SystemExit) and e.code==0:raise
 pack(raw/'failure.log.gz',traceback.format_exc().encode());raise
