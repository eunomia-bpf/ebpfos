#!/usr/bin/env python3
"""Scoped derived-object compiler experiment; all execution remains in KVM."""
from pathlib import Path
from recover import recover
import argparse,gzip,hashlib,importlib.util,json,resource,shlex,subprocess,traceback
HERE=Path(__file__).resolve().parent;ROOT=next(p for p in HERE.parents if (p / 'AGENTS.md').is_file())
PRIOR=HERE / '../sched-priority-loop-cost'
FORMS=['clean','pair','quad','oct']
def pack(p,b):p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(gzip.compress(b))
def main():
 resource.setrlimit(resource.RLIMIT_CORE,(0,0))
 p=argparse.ArgumentParser();p.add_argument('--out',required=True,type=Path);p.add_argument('--stage',required=True,choices=['build','native','step',*FORMS,'paired','context']);a=p.parse_args();out=a.out.resolve();out.mkdir(parents=True,exist_ok=True);w=recover(out);attempts=out/'attempts';attempts.mkdir(exist_ok=True);label='%02d-%s'%(len(list(attempts.iterdir()))+1,a.stage);r=attempts/label;r.mkdir()
 def command(name,args):
  args=list(map(str,args));q=subprocess.run(args,capture_output=True);pack(r/(name+'.log.gz'),json.dumps(dict(argv=args,rc=q.returncode)).encode()+b'\n'+q.stdout+q.stderr);q.check_returncode();return q.stdout
 try:
  for f in HERE.iterdir():
   if f.is_file():pack(r/(f.name+'.gz'),f.read_bytes())
  inc=['-I',ROOT/'kernel/tools/lib','-I',ROOT/'kernel/tools/include/uapi'];lib=w/'borrowed-rt/kernel-source/tools/lib/bpf/libbpf.a'
  if a.stage=='build':
   flags=shlex.split(command('llvm-flags',['llvm-config-18','--cxxflags','--ldflags','--system-libs','--libs','all']).decode())
   for source,target in [(HERE/'shape.cpp','shape'),(HERE/'check.cpp','check'),(PRIOR/'shape.cpp','prior-shape')]:command(target+'-build',['clang++-18',*flags,'-O2','-std=c++17',source,'-o',w/target])
   command('semantic-controls',[w/'check',w/'step.bc'])
   for form,group in zip(FORMS,[1,2,4,8]):
    command(form+'-shape',[w/'shape',w/'step.bc',group,w/(form+'.bc')]);command(form+'-emit',['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',w/(form+'.bc'),'-o',w/(form+'.o')]);pack(out/(form+'.o.gz'),(w/(form+'.o')).read_bytes())
   for name in ['paired','context']:command(name+'-build',['clang++-18','-O2','-std=c++17','-static',*inc,'-I',w,'-I',ROOT,HERE/(name+'.cpp'),w/'field_authority.o',w/'field_authority_load.o',lib,'-lelf','-lz','-lzstd','-o',w/name])
   command('entry-step',[w/'prior-shape',w/'borrowed-rt/entry-component/component-final.bc','step',w/'entry-step.bc'])
   for form,group in zip(FORMS,[1,2,4,8]):
    command('entry-'+form,[w/'shape',w/'entry-step.bc',group,w/('entry-'+form+'.bc')]);command('entry-'+form+'-emit',['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',w/('entry-'+form+'.bc'),'-o',w/('entry-'+form+'.o')]);pack(out/('entry-'+form+'.o.gz'),(w/('entry-'+form+'.o')).read_bytes())
   print(label+' variants built',flush=True);return
  helper=ROOT/'experiments/rt-live/component_run.py';spec=importlib.util.spec_from_file_location('transport',helper);t=importlib.util.module_from_spec(spec);spec.loader.exec_module(t);body=helper.read_text().replace('for attempt in 1 2 3 4 5 6 7 8 9 10; do','for attempt in $(/bin/busybox seq 1 60); do').replace('timeout=240','timeout=600').replace('start<240','start<600');exec(compile(body,str(helper),'exec'),t.__dict__);pack(r/'transport.py.gz',body.encode())
  image=w/'measurement-image-01/arch/x86/boot/bzImage';files={'control':w/'control','component.o':w/('base.o' if a.stage=='native' else a.stage+'.o'),'fields.tsv':w/'borrowed-rt/final/fields.tsv'}
  launch='echo 0 > /proc/sys/kernel/bpf_stats_enabled\n/bin/busybox taskset -c 0 /control '+('native' if a.stage=='native' else 'compiled')+' > /output/control.txt 2> /output/control.log\necho $? > /output/control.rc\n'
  if a.stage=='paired':
   command('paired-final-build',['clang++-18','-O2','-std=c++17','-static',*inc,'-I',w,'-I',ROOT,HERE/'paired.cpp',w/'field_authority.o',w/'field_authority_load.o',lib,'-lelf','-lz','-lzstd','-o',w/'paired'])
   files={'control':w/'paired','fields.tsv':w/'borrowed-rt/final/fields.tsv',**{f+'.o':w/(f+'.o') for f in ['step',*FORMS]}};launch='echo 0 > /proc/sys/kernel/bpf_stats_enabled\n/bin/busybox taskset -c 0 /control > /output/control.txt 2> /output/control.log\necho $? > /output/control.rc\n'
  if a.stage=='context':
   image=ROOT/'.build/p-entry-callbacks-20261015/image-controlled/arch/x86/boot/bzImage';files={'control':w/'context','fields.tsv':w/'borrowed-rt/entry-component/fields.tsv',**{f+'.o':w/('entry-'+f+'.o') for f in FORMS}};launch='/control __accumulate_pelt_segments > /output/control.txt 2> /output/control.log\necho $? > /output/control.rc\n'
  t.guest(w,r,image,files,launch,label);rc=gzip.decompress((r/label/'control.rc.gz').read_bytes()).strip();print(label+' guest rc='+rc.decode(),flush=True);assert rc==b'0','controller failed; refusal/failure raw retained'
 except BaseException:pack(r/'failure.log.gz',traceback.format_exc().encode());raise
if __name__=='__main__':main()
