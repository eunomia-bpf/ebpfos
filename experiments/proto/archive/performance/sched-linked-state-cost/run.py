#!/usr/bin/env python3
"""Prepare native callers; retain the complete RT object for separate KVM arms."""
from pathlib import Path
import argparse,gzip,hashlib,importlib.util,json,resource,shlex,subprocess,traceback
HERE=Path(__file__).resolve().parent;ROOT=next(p for p in HERE.parents if (p / 'AGENTS.md').is_file())
RT=ROOT/'.build/rt-scheduler-switch-20261015-05'
LIB=ROOT/'.build/u-scheduler-image-storage-20261015/image/tools/bpf/resolve_btfids/libbpf/libbpf.a'
NAMES=['__init_swait_queue_head','__init_waitqueue_head','completion_done','try_wait_for_completion','init_cfs_rq','init_dl_bw','init_dl_rq_bw_ratio','avg_vruntime','housekeeping_enabled','sched_clock_stable']
def pack(path,data):path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(gzip.compress(data))
def main():
 resource.setrlimit(resource.RLIMIT_CORE,(0,0))
 p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);p.add_argument('--stage',choices=['build','native','compiled'],required=True);a=p.parse_args();out=a.out.resolve();out.mkdir(parents=True,exist_ok=True);w=out/'work';w.mkdir(exist_ok=True);attempts=out/'attempts';attempts.mkdir(exist_ok=True);label='%02d-%s'%(len(list(attempts.iterdir()))+1,a.stage);r=attempts/label;r.mkdir()
 for f in HERE.iterdir():
  if f.is_file():pack(r/(f.name+'.gz'),f.read_bytes())
 def command(label,args):
  args=list(map(str,args));q=subprocess.run(args,capture_output=True);pack(r/(label+'.log.gz'),json.dumps(dict(argv=args,rc=q.returncode)).encode()+b'\n'+q.stdout+q.stderr);q.check_returncode();return q.stdout
 try:
  inputs={'object':RT/'final/component.o','fields':RT/'final/fields.tsv','library':RT/'final/component-contracts.bc','image':RT/'native-build/image/arch/x86/boot/bzImage','btf':RT/'native-build/image/vmlinux'}
  hashes={key:dict(path=str(path),sha256=hashlib.sha256(path.read_bytes()).hexdigest()) for key,path in inputs.items()}
  if a.stage=='build':
   pack(out/'borrowed-inputs.json.gz',json.dumps(hashes).encode());selected=json.loads(gzip.decompress((RT/'selection.json.gz').read_bytes()));ids={x['function']:x['id'] for x in selected};(w/'selection.txt').write_text(''.join(str(ids[name])+' '+name+'\n' for name in NAMES));flags=shlex.split(command('llvm-flags',['llvm-config-18','--cxxflags','--ldflags','--system-libs','--libs','core','irreader']).decode());inc=['-I',ROOT/'kernel/tools/lib','-I',ROOT/'kernel/tools/include/uapi']
   command('inspect-build',['clang++-18',*flags,'-O2','-std=c++17',*inc,HERE/'inspect.cpp',LIB,'-lelf','-lz','-lzstd','-o',w/'inspect']);command('inspect',[w/'inspect',inputs['library'],inputs['btf'],w/'selection.txt',w]);pack(out/'selection.csv.gz',(w/'selection.csv').read_bytes())
   for name in ['field_authority','field_authority_load']:command(name+'-build',['clang-18','-O2',*inc,'-I',ROOT/'kernel/tools/include','-c',ROOT/('tools/componentizer/idioms/'+name+'.c'),'-o',w/(name+'.o')])
   command('control-build',['clang++-18','-O2','-std=c++17','-static',*inc,'-I',w,'-I',ROOT,HERE/'control.cpp',w/'field_authority.o',w/'field_authority_load.o',LIB,'-lelf','-lz','-lzstd','-o',w/'control'])
   for name in ['members.h','layout.h','control']:pack(out/(name+'.gz'),(w/name).read_bytes())
   print(label+' built unchanged-object diagnostic',flush=True);return
  expected=json.loads(gzip.decompress((out/'borrowed-inputs.json.gz').read_bytes()));assert hashes==expected,'RT changed the borrowed inputs; rebuild'
  transport=ROOT/'experiments/rt-live/component_run.py';spec=importlib.util.spec_from_file_location('transport',transport);t=importlib.util.module_from_spec(spec);spec.loader.exec_module(t);source=transport.read_text().replace('for attempt in 1 2 3 4 5 6 7 8 9 10; do','for attempt in $(/bin/busybox seq 1 60); do');exec(compile(source,str(transport),'exec'),t.__dict__);pack(r/'transport.py.gz',source.encode());files={'control':w/'control','component.o':inputs['object'],'fields.tsv':inputs['fields']};launch='echo 0 > /proc/sys/kernel/bpf_stats_enabled\n/bin/busybox taskset -c 0 /control '+a.stage+' > /output/control.txt 2> /output/control.log\necho $? > /output/control.rc\n';image=Path(json.loads(gzip.decompress((out/'measurement-image.json.gz').read_bytes()))['image'])/'arch/x86/boot/bzImage';t.guest(w,r,image,files,launch,label);assert gzip.decompress((r/label/'control.rc.gz').read_bytes()).strip()==b'0','controller failed; raw retained';print(label+' KVM arm complete',flush=True)
 except BaseException:pack(r/'failure.log.gz',traceback.format_exc().encode());raise
if __name__=='__main__':main()
