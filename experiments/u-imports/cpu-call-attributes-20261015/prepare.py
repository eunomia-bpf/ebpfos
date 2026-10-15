"""Check native-call attribute isolation and the complete ownership17 cohort."""
from pathlib import Path
import gzip,hashlib,json,os,resource,shutil,subprocess,tarfile
ROOT=Path('/workspaces/repository');B=ROOT/'.build/u-cpu-call-attributes-20261015';R=ROOT/'results/u-cpu-call-attributes-20261015';OLD=ROOT/'results/u-cpu-storage-calls-20261015';PRE=ROOT/'results/u-native-forwarding-20261015';IMAGE=ROOT/'.build/p-native-next-layer-bulk-20261014/image'
env=dict(os.environ,EBPFOS_TYPE_BTF=str(IMAGE/'vmlinux'),EBPFOS_NATIVE_SET=str(ROOT/'experiments/p-asm-files/native-next-layer-bulk-20261014.def'))
def run(label,args,ok=True):
 args=list(map(str,args));p=subprocess.run(args,capture_output=True,env=env);(R/(label+'.gz')).write_bytes(gzip.compress(json.dumps(dict(argv=args,rc=p.returncode)).encode()+b'\n'+p.stdout+p.stderr));
 if ok:p.check_returncode()
 return p
if __name__=='__main__':
 resource.setrlimit(resource.RLIMIT_CORE,(0,0))
 shutil.copytree(B/'source',B/'source-after',dirs_exist_ok=True)
 for name in ['cpu_storage_calls.h','test_cpu_storage_calls.cpp']:
  p=Path('tools/componentizer/native_set')/name;(B/'source-after'/p).write_bytes((ROOT/p).read_bytes())
 with tarfile.open(OLD/'final-derived-artifacts.tar.gz')as a:
  for name in ['loader','driver','libbpf/libbpf.so.1.8.0']:
   p=B/name;p.parent.mkdir(exist_ok=True);p.write_bytes(a.extractfile(name).read());p.chmod(0o755)
 (B/'libbpf/libbpf.so.1').symlink_to('libbpf.so.1.8.0')
 flags=subprocess.check_output(['llvm-config-18','--cxxflags','--ldflags','--system-libs','--libs','all'],text=True).split()
 common=['clang++-18','-O0',*flags,'-std=c++17','-Ikernel/tools/lib','-Ikernel/tools/include']
 run('controls-after-build',[*common,B/'source-after/tools/componentizer/native_set/test_cpu_storage_calls.cpp',IMAGE/'tools/bpf/resolve_btfids/libbpf/libbpf.a','-lelf','-lz','-lzstd','-o',B/'controls-after'])
 print(run('controls-after',[B/'controls-after',B/'control.bc']).stdout.decode(),flush=True)
 for arm,source in [('before','source'),('after','source-after')]:
  run(arm+'-plugin-build',[*common,'-shared','-fPIC','-Wl,-z,defs','-L'+str(B/'libbpf'),'-Wl,-rpath,'+str(B/'libbpf'),B/source/'tools/componentizer/whole_kernel/subprograms.cpp','-l:libbpf.so.1','-lelf','-lz','-lzstd','-o',B/(arm+'.so')])
 previous=[x for x in json.load(gzip.open(OLD/'objects.json.gz','rt'))if x['arm']=='after'];assert len(previous)==17
 objects=[]
 with tarfile.open(OLD/'final-derived-artifacts.tar.gz')as archive:
  for row in previous:
   id=str(row['id']);d=B/id;d.mkdir(exist_ok=True);(d/'types.bc').write_bytes(gzip.decompress((PRE/(id+'-after-types.bc.gz')).read_bytes()))
   table=archive.extractfile(id+'/after.fields').read()
   for arm in ['before','after']:
    run(id+'-'+arm+'-product',['opt-18','-load-pass-plugin='+str(B/(arm+'.so')),'-passes=ebpfos-component-subprograms,verify',d/'types.bc','-o',d/(arm+'-product.bc')])
    run(id+'-'+arm+'-driver',[B/'driver','--input',d/(arm+'-product.bc'),'--entry',row['function'],'--btf','/workspaces/canonical/20261006-2d3e88d9f/vmlinux.btf','--out',d/(arm+'.bc')])
    run(id+'-'+arm+'-codegen',['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',d/(arm+'.bc'),'-o',d/(arm+'.o')])
    sha=hashlib.sha256((d/(arm+'.o')).read_bytes()).hexdigest();assert sha==row['object_sha256'],(id,arm,'original object changed')
    (d/(arm+'.fields')).write_bytes(table)
    objects.append(dict(row,arm=arm,object_sha256=sha,authority_sha256=hashlib.sha256(table).hexdigest()))
    for suffix in ['.bc','-product.bc']:
     p=d/(arm+suffix);(R/(id+'-'+arm+suffix+'.gz')).write_bytes(gzip.compress(p.read_bytes()));p.unlink()
   (d/'types.bc').unlink();print(id,'both complete ELFs equal prior measured candidate',flush=True)
 (B/'objects.json').write_text(json.dumps(objects));(R/'objects.json.gz').write_bytes(gzip.compress(json.dumps(objects).encode()))
