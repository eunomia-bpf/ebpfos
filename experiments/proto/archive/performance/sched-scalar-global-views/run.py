#!/usr/bin/env python3
"""Build the compiler/metadata prototype and run separate same-image KVM arms."""
from pathlib import Path
import argparse,gzip,hashlib,importlib.util,json,os,shlex,subprocess,traceback
HERE=Path(__file__).resolve().parent;ROOT=next(p for p in HERE.parents if (p / 'AGENTS.md').is_file())
RT=ROOT/'.build/rt-scheduler-switch-20261015-05'
COST=ROOT/'results/proto-sched-linked-state-cost-20261015-01'
BASE=Path('/var/tmp/sc-native-inline-cr4-20261012/image')
LIB=ROOT/'.build/u-scheduler-image-storage-20261015/image/tools/bpf/resolve_btfids/libbpf/libbpf.a'
def pack(path,data):path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(gzip.compress(data))
def main():
 p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);p.add_argument('--stage',choices=['build','image','native','baseline','views','negative','paired'],required=True);a=p.parse_args();out=a.out.resolve();out.mkdir(parents=True,exist_ok=True);w=out/'work';w.mkdir(exist_ok=True);r=out/('%02d-%s'%(len([x for x in out.iterdir() if x.is_dir() and x.name!='work'])+1,a.stage));r.mkdir();
 for f in HERE.iterdir():
  if f.is_file():pack(r/(f.name+'.gz'),f.read_bytes())
 def command(label,args,**kw):
  args=list(map(str,args));q=subprocess.run(args,capture_output=True,**kw);pack(r/(label+'.log.gz'),json.dumps(dict(argv=args,rc=q.returncode)).encode()+b'\n'+q.stdout+q.stderr);q.check_returncode();return q.stdout
 try:
  if a.stage=='build':
   flags=shlex.split(command('flags',['llvm-config-18','--cxxflags','--ldflags','--system-libs','--libs','all']).decode());inc=['-I',ROOT/'kernel/tools/lib','-I',ROOT/'kernel/tools/include/uapi']
   for name in ['shape','negative']:command(name+'-build',['clang++-18',*flags,'-O2','-std=c++17',*inc,HERE/(name+'.cpp'),LIB,'-lelf','-lz','-lzstd','-o',w/name])
   (w/'selection.txt').write_text('housekeeping_enabled\nsched_clock_stable\n');command('shape',[w/'shape',RT/'final/component-final.bc',COST/'work/measurement-image-02/vmlinux',COST/'work/with-carrier.o',w/'selection.txt',w/'views.bc',w/'views.tsv']);command('emit',['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',w/'views.bc','-o',w/'views.o']);pack(out/'views.o.gz',(w/'views.o').read_bytes());pack(out/'views.tsv.gz',(w/'views.tsv').read_bytes())
   views=[line.split() for line in (w/'views.tsv').read_text().splitlines()];args=['llvm-objcopy-18']
   for alias,owner,offset,size,type,section,section_offset in views:args+=['--add-symbol',alias+'='+section+':'+section_offset+',global,object']
   command('aliases',[*args,COST/'work/with-carrier.o',w/'with-views.o'])
   for label,alias,mode in [('store32',views[1][0],'store'),('store64',views[0][0],'store'),('wide32',views[1][0],'wide')]:command(label,[w/'negative',w/'views.bc',alias,mode,w/(label+'.bc')]);command(label+'-emit',['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',w/(label+'.bc'),'-o',w/(label+'.o')]);pack(out/(label+'.o.gz'),(w/(label+'.o')).read_bytes())
   command('negative-loader',['clang++-18','-O2','-static','-std=c++17',*inc,HERE/'negative_load.cpp',LIB,'-lelf','-lz','-lzstd','-o',w/'negative-load']);print(r.name+' compiler/metadata ready',flush=True);return
  if a.stage=='image':
   helper=(ROOT/'tools/componentizer/native_set/relink_registered_image.py').read_text();old='Path(__file__).resolve().with_name("append_storage_views.cpp" if args.btf_source else "prepare_global_vars.cpp")';assert helper.count(old)==1;helper=helper.replace(old,'Path('+repr(str(HERE/'append_views.cpp'))+')');(w/'image.py').write_text(helper);pack(r/'image-helper.py.gz',helper.encode());env=dict(os.environ,PX2_SCALAR_VIEWS=str(w/'views.tsv'));command('image',['python3',w/'image.py','--base',BASE,'--source',ROOT/'kernel','--native-set',COST/'work/transport-native.def','--machine-object',w/'with-views.o','--btf-source',COST/'work/measurement-image-02/vmlinux','--output',w/'image','--raw',r/'link','--pahole',ROOT/'.build/p-native-record-abi-20261014/toolchain/pahole-build/pahole'],env=env);print(r.name+' alias metadata image ready',flush=True);return
  transport=ROOT/'experiments/rt-live/component_run.py';spec=importlib.util.spec_from_file_location('transport',transport);t=importlib.util.module_from_spec(spec);spec.loader.exec_module(t);source=transport.read_text().replace('for attempt in 1 2 3 4 5 6 7 8 9 10; do','for attempt in $(/bin/busybox seq 1 60); do');exec(compile(source,str(transport),'exec'),t.__dict__);pack(r/'transport.py.gz',source.encode())
  if a.stage=='paired':
   inc=['-I',ROOT/'kernel/tools/lib','-I',ROOT/'kernel/tools/include/uapi'];costw=COST/'work';command('paired-build',['clang++-18','-O2','-static','-std=c++17',*inc,'-I',costw,'-I',ROOT,HERE/'paired.cpp',costw/'field_authority.o',costw/'field_authority_load.o',LIB,'-lelf','-lz','-lzstd','-o',w/'paired']);files={'paired':w/'paired','baseline.o':RT/'final/component.o','views.o':w/'views.o','fields.tsv':RT/'final/fields.tsv'};launch='echo 0 > /proc/sys/kernel/bpf_stats_enabled\n/bin/busybox taskset -c 0 /paired > /output/control.txt 2> /output/control.log\necho $? > /output/control.rc\n'
  elif a.stage=='negative':files={'negative-load':w/'negative-load',**{n+'.o':w/(n+'.o') for n in ['store32','store64','wide32']}};launch='/negative-load > /output/control.txt 2> /output/control.log\necho $? > /output/control.rc\n'
  else:files={'control':COST/'work/control','component.o':w/'views.o' if a.stage=='views' else RT/'final/component.o','fields.tsv':RT/'final/fields.tsv'};launch='echo 0 > /proc/sys/kernel/bpf_stats_enabled\n/bin/busybox taskset -c 0 /control '+('native' if a.stage=='native' else 'compiled')+' > /output/control.txt 2> /output/control.log\necho $? > /output/control.rc\n'
  label=a.stage;t.guest(w,r,w/'image/arch/x86/boot/bzImage',files,launch,label);assert gzip.decompress((r/label/'control.rc.gz').read_bytes()).strip()==b'0','guest failed, raw retained';print(r.name+' KVM complete',flush=True)
 except BaseException:pack(r/'failure.log.gz',traceback.format_exc().encode());raise
if __name__=='__main__':main()
