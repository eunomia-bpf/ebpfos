#!/usr/bin/env python3
"""Rebind the retained 135-member scheduler object using typed Linux storage."""
import argparse,csv,gzip,hashlib,importlib.util,io,json,os,resource,shlex,subprocess,tarfile,traceback
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=next(p for p in HERE.parents if (p / 'AGENTS.md').is_file())
RT=ROOT/'.build/rt-scheduler-component-20261015-01'
IMAGE=ROOT/'.build/u-scheduler-image-storage-20261015/image'
LIB=Path('/workspaces/canonical/20261006-2d3e88d9f/libbpf-current-cc0b.a')
def pack(p,b):p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(gzip.compress(b))
def main():
 resource.setrlimit(resource.RLIMIT_CORE,(0,0))
 p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);p.add_argument('--stage',choices=['build','finalize','authority','fields-refresh','load'],required=True);a=p.parse_args();out=a.out.resolve();out.mkdir(exist_ok=True);w=out/'work';w.mkdir(exist_ok=True);attempts=out/'attempts';attempts.mkdir(exist_ok=True);receipt=attempts/f'{len(list(attempts.iterdir()))+1:02}-{a.stage}';receipt.mkdir()
 for f in HERE.iterdir():
  if f.is_file():pack(receipt/(f.name+'.gz'),f.read_bytes())
 env=dict(os.environ,EBPFOS_TYPE_BTF=str(IMAGE/'vmlinux'))
 def cmd(name,args):
  args=list(map(str,args));r=subprocess.run(args,capture_output=True,env=env);pack(receipt/(name+'.log.gz'),json.dumps(dict(argv=args,rc=r.returncode)).encode()+b'\n'+r.stdout+r.stderr)
  if r.returncode:raise RuntimeError(name+': '+r.stderr.decode(errors='replace')[-2500:])
  return r.stdout
 try:
  if a.stage in ['build','finalize']:
   source=w/'source'
   if not source.exists():
    source.mkdir();archive=cmd('snapshot',['tar','-czf','-','--exclude=__pycache__','tools/componentizer']);(out/'compiler-source.tar.gz').write_bytes(archive)
    with tarfile.open(out/'compiler-source.tar.gz','r:gz') as t:t.extractall(source,filter='data')
    (source/'link.cpp').write_bytes((HERE / 'link.cpp').read_bytes())
    pack(out/'source-status.gz',cmd('git-status',['git','status','--short']));pack(out/'source-diff.gz',cmd('git-diff',['git','diff','HEAD','--','tools/componentizer']))
   flags=shlex.split(cmd('flags',['llvm-config-18','--cxxflags','--ldflags','--system-libs','--libs','all']).decode())
   inc=['-I',RT/'headers/tools/lib','-I',RT/'headers/tools/include'];common=['clang++-18',*flags,'-std=c++17','-O2',*inc]
   for name,rel,extra in [('storage','native_set/kernel_global_storage_pass.cpp',['-fPIC','-shared']),('driver','whole_kernel/batch_driver.cpp',[]),('fields','idioms/field_write_table.cpp',[])]:
    if a.stage=='build':cmd(name+'-build',[*common,*extra,source/'tools/componentizer'/rel,'-l:libbpf.so.1','-lelf','-lz','-o',w/name])
   cmd('link-build',[*common,HERE / 'link.cpp',LIB,'-lelf','-lz','-lzstd','-o',w/'link'])
   cmd('inspect-build',[*common,HERE / 'inspect.cpp','-o',w/'inspect'])
   units=w/'bound';units.mkdir(exist_ok=True);selected=list((RT/'entries').read_text().splitlines());paths=[]
   # Borrow the retained narrow source units, never the canonical IR or images.
   for unit in sorted((RT/'units').glob('*.bc'),key=lambda x:int(x.stem)):
    if a.stage=='finalize':continue
    target=units/unit.name;cmd('storage-'+unit.stem,['opt-18','-load-pass-plugin='+str(w/'storage'),'-passes=ebpfos-native-kernel-globals,globaldce,verify',unit,'-o',target]);paths.append(target)
   assert len(selected)==135
   if a.stage=='build':assert len(paths)==135
   if a.stage=='build':cmd('join',['llvm-link-18',*paths,'-o',w/'component.bc'])
   if a.stage=='build':cmd('driver',[w/'driver','--input',w/'component.bc','--entry-list',RT/'entries','--btf',IMAGE/'vmlinux','--out',w/'load-component.bc'])
   cmd('collapse',[w/'link',w/'load-component.bc',IMAGE/'vmlinux',w/'linked.bc'])
   cmd('inspect',[w/'inspect',w/'linked.bc',w/'allocations.csv',w/'arguments.csv'])
   cmd('verify',['opt-18','-passes=verify',w/'linked.bc','-disable-output'])
   cmd('emit',['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',w/'linked.bc','-o',w/'linked.o'])
   cmd('fields',[w/'fields','--input',w/'linked.bc','--btf',IMAGE/'vmlinux','--table',w/'scalar.tsv','--report',w/'writes.tsv','--load-table',w/'fields.tsv'])
   for f in ['component.bc','load-component.bc','linked.bc','linked.o','fields.tsv','scalar.tsv','writes.tsv','allocations.csv','arguments.csv']:pack(out/(f+'.gz'),(w/f).read_bytes())
   identities={str(x):hashlib.sha256(x.read_bytes()).hexdigest() for x in [IMAGE/'vmlinux',IMAGE/'arch/x86/boot/bzImage',RT/'loader']};pack(out/'identities.json.gz',json.dumps(identities).encode());print('135 typed-storage members linked',flush=True);return
  if a.stage=='fields-refresh':
   current=w/receipt.name;current.mkdir();archive=cmd('snapshot',['tar','-czf','-','--exclude=__pycache__','tools/componentizer']);(receipt/'compiler-source.tar.gz').write_bytes(archive)
   with tarfile.open(receipt/'compiler-source.tar.gz','r:gz') as t:t.extractall(current,filter='data')
   pack(receipt/'source-diff.gz',cmd('git-diff',['git','diff','HEAD','--','tools/componentizer']))
   flags=shlex.split(cmd('flags',['llvm-config-18','--cxxflags','--ldflags','--system-libs','--libs','all']).decode())
   cmd('fields-build',['clang++-18',*flags,'-std=c++17','-O2','-I',RT/'headers/tools/lib','-I',RT/'headers/tools/include',current/'tools/componentizer/idioms/field_write_table.cpp','-l:libbpf.so.1','-lelf','-lz','-o',w/'fields'])
   cmd('fields',[w/'fields','--input',w/'linked.bc','--btf',IMAGE/'vmlinux','--table',w/'scalar.tsv','--report',w/'writes.tsv','--load-table',w/'fields.tsv'])
   for f in ['fields.tsv','scalar.tsv','writes.tsv']:pack(receipt/(f+'.gz'),(w/f).read_bytes())
   print('Current source writer compiler built; BPF object unchanged',flush=True);return
  if a.stage=='authority':
   flags=shlex.split(cmd('flags',['llvm-config-18','--cxxflags','--ldflags','--system-libs','--libs','all']).decode())
   cmd('authority-build',['clang++-18',*flags,'-std=c++17','-O2','-I',w/'source','-I',RT/'headers/tools/lib','-I',RT/'headers/tools/include',HERE / 'authority.cpp',LIB,'-lelf','-lz','-lzstd','-o',w/'authority'])
   original=ROOT/'results/rt-scheduler-component-20261015-01/joined-fields.tsv.gz';(w/'original-fields.tsv').write_bytes(gzip.decompress(original.read_bytes()));pack(out/'retained-source-fields.tsv.gz',(w/'original-fields.tsv').read_bytes())
   old=ROOT/'.build/wk-whole-kernel/pinned-inputs/context-assembly-024730ba1/image/vmlinux'
   cmd('translate',[w/'authority',old,IMAGE/'vmlinux',w/'original-fields.tsv',w/'translated-fields.tsv',w/'type-map.csv'])
   rows=set();columns=['function','btf_id','offset','size']
   for f in ['translated-fields.tsv','fields.tsv']:
    for row in csv.DictReader(io.StringIO((w/f).read_text()),delimiter='\t'):rows.add(tuple(row[k] for k in columns))
   with (w/'joined-fields.tsv').open('w') as stream:
    writer=csv.writer(stream,delimiter='\t',lineterminator='\n');writer.writerow(columns);writer.writerows(sorted(rows))
   for f in ['translated-fields.tsv','joined-fields.tsv','type-map.csv']:pack(out/(f+'.gz'),(w/f).read_bytes())
   print('Retained source writes translated by exact complete type graphs',flush=True);return
  path=ROOT/'experiments/rt-live/component_run.py';spec=importlib.util.spec_from_file_location('transport',path);t=importlib.util.module_from_spec(spec);spec.loader.exec_module(t)
  fields=w/('joined-fields.tsv' if (w/'joined-fields.tsv').exists() else 'fields.tsv')
  pack(receipt/'fields.tsv.gz',fields.read_bytes());pack(receipt/'object.json.gz',json.dumps(dict(sha256=hashlib.sha256((w/'linked.o').read_bytes()).hexdigest())).encode())
  t.guest(w,out,IMAGE/'arch/x86/boot/bzImage',{'loader':RT/'loader','component.o':w/'linked.o','fields.tsv':w/('joined-fields.tsv' if (w/'joined-fields.tsv').exists() else 'fields.tsv')},'/bin/busybox taskset -c 0 /loader /component.o /output/component /fields.tsv > /output/loader.log 2>&1\necho $? > /output/loader.rc\n',receipt.name)
  print('Whole-object KVM verdict retained; load-only entry never executed',flush=True)
 except BaseException:pack(receipt/'failure.log.gz',traceback.format_exc().encode());raise
if __name__=='__main__':main()
